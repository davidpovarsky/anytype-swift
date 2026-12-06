# Original document Tasks completion and reopening

## Source and delivered behavior

Product source: `fa34e0fab3009abe618f4c2bd0b0b92d044165f4`, based on the accepted current root `6edc529679eb67ddde5b9621d1571bd669e36bac`.
Branch: `codex/chatgpt-wave15-next-task-completion-20261206`.
Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`; worker: `agent-30674a23edc04dc3b3771c6d255c64dd`; Heartbeat run: `chat-b7578f4c020e43849da5337f9fd906ab`.

The original Sidebar Tasks facet previously displayed checkbox status and navigated to a block. It now has a separate, accessible 44-point complete/reopen action. The text action still uses the existing exact-block navigation. Original keyboard navigation, row identity, rotor entries and scroll anchors remain.

The action captures an explicit desired checked value. It verifies the current account, Space, native document, window, owner, original block path, checkbox kind and exact task bytes before calling the original `BlockActionHandler.checkbox(selected:blockId:)` route. When the current checked value already equals the requested value, it does not dispatch another command, but still validates scope and content first. A capture that was already satisfied cannot reverse a newer native state.

The original captured command admission, pending/reconciliation/retained-input checks, original command tracking and native service remain authoritative. There is no new writer, queue, store, SDK producer or local checked-state mutation. The original command returns Void: the consumer records an attempted dispatch, not persistence acknowledgement. The visible checked state comes only from the original native document projection and publication.

A narrow byte-exact comparison for Tasks rows allows a canonical-equivalent but byte-distinct native text or identity update to refresh the displayed row. Original task projection types are preserved. Rejection rebuilds from actual native data and then displays the failure; a later valid native refresh clears the old error.

## Exact five changed paths

- `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaTaskCompletionIntent.swift`
- `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaTaskCompletionIntentTests.swift`
- `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeTaskCompletion.swift`
- `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift`
- `AnyTypeTests/Pinkha/PinkhaNativeTaskCompletionTests.swift`

No original handler, VM, Services, SDK, Host, Coordinator, publisher or synchronization code was changed. The source diff is SHA256 `a8f9fe1315fcc6f1ddcdcc45095056094370ccb84d516a2f4dbbbfe3f15f48f0`.

## Actual native component result

The original full PinkhaKit graph and original clean TorahInspectorKit dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` were built and run on Mac1 using Xcode 27.0 / 27A266a, Swift 6.4 and macOS SDK 27.0. This was not a substituted model or copied miniature package.

Native dispatch: **2026-12-06T04:17:28.388755+00:00**.
Native terminal: **2026-12-06T04:18:31.523039+00:00**.
Actual child: **44668**, exit **0**, no timeout.
**Six real XCTest methods passed, zero failures:**

- `testAlreadySatisfiedCaptureCannotReverseANewerNativeState`
- `testCanonicalEquivalentScopeIdentityAndTextRemainByteDistinct`
- `testCompleteAndReopenKeepTheExplicitCapturedValue`
- `testEmptyTaskTextIsValidButEmptyNativeIdentityIsRejected`
- `testNewerDesiredStateDoesNotInvertOrDispatchAgain`
- `testScopeBlockAndContentMustMatchBeforeAlreadyDesiredNoOp`

The command was:

```text
/usr/bin/xcrun swift test
  --package-path /Users/m1/builds/pinkha-next-255b921a/task-completion/Modules/PinkhaKit
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-outline-filter
  --cache-path /Users/m1/caches/pinkha-next-255b921a-outline-filter
  --disable-automatic-resolution --jobs 1
  --filter PinkhaTaskCompletionIntentTests
```

All **255 source/App inputs and 417 dependency inputs** were identical before and after. The original pin, mirrors and package configuration were unchanged. The prior 7dea native5 executable and complete 38-file bundle were checked against their sealed manifest before the owned compatible cache was reused; prior source pointers were preserved. The root's cache-docx was not used.

The new complete XCTest bundle has **38 regular members**. The executed binary is **28,124,256 bytes**, SHA256 `3857459e575535e68d39671d1d783b8f5238fafc7e458f0ea342b03bc612bedc`. Bundle manifest SHA256: `e465263e8b81bc0d88ce03a9f22ff1158b7580b265946552b8aa8caa7c608b36`.
Raw native log SHA256: `9cb1d1a2b3f198cfb807511beae2c15e4733c4245382cff781a82ba4a35b0b8c`.
Controller SHA256: `ac59dbd5a99b1bebcdf70a2cd8851bcd5016592fb46994037bfbf18f49107969`.

### Original unsuccessful attempt and controller exception are retained

R1 ended at 04:10:10 UTC with **NO_DISPATCH / zero tests**. Numeric libproc admission succeeded and disk/process headroom fit, but free memory was 30% of 16 GiB while the concurrent declared workload required 5.5 GiB. No native child or native lease was created. It is not a test failure.

R2 followed the engine owner's actual 04:16:10 terminal event. It retained the PDF owner's declared footprint, actual live leases and unchanged own/shared safety margins. Its actual admission had 37% memory free, 14,324,604,928 bytes disk free and 1,285 effective UID process slots.

After all six tests passed and the full binary had been copied, the controller's final process-closure code raised `AttributeError("'PosixPath' object has no attribute 'pid'")`: a local path variable reused the earlier child variable name. Therefore the **original controller exit remains 1** and its original receipt remains unchanged. This is separate from actual XCTest success.

A separate bounded reconciliation at **04:19:35 UTC** used the captured actual child ID 44668. Both kernel child and process-group signal-zero probes returned ESRCH, original libproc PGRP_ONLY returned zero bytes and no members, the actual direct SwiftPM lease was finished with exit0, and the owned workspace/cache locks were available. No process was stopped, no foreign PID was acted on and no test was replayed. Reconciliation SHA256: `ce6946456669396aa483b1ef59dc68e80db9bac44fb32669557ae2bd868668d8`.

## App evidence and remaining acceptance

Actual five-file Swift grammar parsing passed at 03:45:29 UTC. The original `AnytypeTests` target, PBX synchronized source root, exception set, physical case-insensitive file identity and original test plan prove the six new App methods are configured members of the genuine original target. The file is not excluded by that target's original exception list.

Those six App methods use real original Services `BlockInformation` / `BlockText` values and the production downstream helper. They are **NOT_RUN**. Configured membership and grammar are not compiled XCTest discovery, whole-App typechecking, original handler/RPC execution, lifecycle/permission acceptance or mounted UI proof. Native document synchronization, iPad/iPhone, VoiceOver, keyboard and actual complete/reopen UI acceptance remain open. No real user's data was modified by these tests.

The root independently reviewed the Core intent, all six Core tests and Sidebar publication/error behavior. The engine worker independently traced the new adapter through the original Context, checkbox handler, rich-command capture and document permission gates. Both source reviews were clear; neither is presented as App runtime evidence.

## Ownership and source custody

Fresh checks on Asana, Development Heartbeat, GitHub and the three existing host inventories preceded the five-path claim. Mac1 and Mac2 each had 37 registered worktrees inspected; the GCP mirror had 30 present worktrees. All scoped dirty/index/untracked counts and audit errors were zero. The 65 absent GCP registrations were explicitly retained as unknown, never used as proof that an earlier owner had released work.

Asana Sidebar claim: `1221197354352050` on parent `1220172423938123`. The protected original Sidebar, native editor, image-capture, SDK/T5, formatter and Quick Capture producers were not taken over.

The first isolated worktree preparation exposed an empty sparse index and stopped before source writes. Its raw failure was retained. Only the worker's newly created empty index was materialized using `git read-tree -m -u HEAD`; the accepted base and original worktrees were unchanged. The subsequent five source files were normally committed and pushed, with exact GitHub readback.

## Closed evidence packet

Packet:

`/Users/m1/builds/pinkha-next-255b921a/task-completion-native/task-completion-fa34e0f-evidence.tar.gz`

- Size: **11033308 bytes**
- SHA256: `04db5808c5d74f4fc221955a99a836f83858199036189e2a8b39748c45fbab94`
- **778 regular members, 777 indexed files plus lowercase manifest.json, zero links**
- Manifest SHA256: `1d4dd4014406cd700e793a8ef366a26840f1825dcfd457e7c7124ce86bf5d364`
- Original native receipt SHA256: `75a29ee7ef0c2c5b45f3ba86e45c630258cb02be6632653b0cc336d3d5fbb646`
- Every member was reopened and checked for exact size, SHA256 and mode at **2026-12-06T04:21:17.797684+00:00**.

It includes the full frozen source/dependency graph, new actual binary, original R1/R2 controllers and receipts, raw log, actual admission arrays, closure reconciliation, original native API contracts, grammar/target membership, fresh ownership evidence, normal publication and preparation failures. Parent integration/archive is a separate custody step.

## Whole-project continuation

The latest complete project scan at the time of this source claim had 150 tasks and 99 open. No parent or IDEA task is marked completed by this component result.

| IDEA | Preserved work / remaining acceptance |
| --- | --- |
| 01 Source basket | Original identity/performance and retained-excerpt work remain; original retention/provider and mounted acceptance stay with their owners. |
| 02 Recognition | Accepted occurrence review remains; original consent/provider flow and mounted UI remain open. |
| 03 Questions | Review/removal, canonical linked sources, reverse linked questions and presentation-generation work remain; real App/store acceptance remains open. |
| 04 Canonical formatting | Original formatter owner and source retained. |
| 05 Backlinks | Original T5/query retained; accepted related-document navigation does not claim global ACL or mounted acceptance. |
| 06 Topic board | Original canonical topics/adaptive board retained; no duplicate global index or invented topic query. |
| 07 History | Accepted original block preview retained; restore/checkpoint/naming producers stay with their owners. |
| 08 Quick Capture | Original service, draft, lifetime and registration owners retained. |
| 09 Comparison | Accepted original comparison differences retained; original panes, editions and insertion remain authoritative. |

The next read-only workflow audit examines direct original file/media preview from the Files facet, which currently offers reveal-in-editor only. Any new implementation requires a fresh exact-path claim and retains the original preview/router/download provider and real dismissal completion.
