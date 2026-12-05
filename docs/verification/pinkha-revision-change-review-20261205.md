# IDEA 07 — review a changed block in its original historical edition

## Scope and source

This is a downstream historical-preview feature for the existing Anytype/Pinkha revision history. Implementation commit: `9a9b120bf7864a4a2fa1880f032bc139e126273a`, based on `e97d0033b49718c207f41e578cfe98f0b6a99cfc`, branch `codex/chatgpt-wave15-next-revision-review-20261205`.

Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`. Agent: `agent-30674a23edc04dc3b3771c6d255c64dd`. Heartbeat run: `chat-b7578f4c020e43849da5337f9fd906ab`. IDEA 07 task: `1219878944126484`; allocation comment: `1221196211985116`, 2026-12-05 22:42:57 UTC. Parent integration journal: `1221195729950908`.

The former comparison showed before/after text and moved-block information, but supplied no action to inspect that block in the actual historical editor. Each existing side now has an explicit open-block action. Added blocks have only an after action; removed blocks have only a before action. A block with empty text still exists and remains reviewable.

## Implementation

Exactly three product/test files changed:

| File | SHA-256 at the tested source |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionChangeReview.swift` | `5564dd86b8fab62eb0671e39f84aff09438b458448f42b30d281482601001e0a` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaRevisionChangeReviewTests.swift` | `cf43cbffe71c6513058988c7b93d66e8ea44dcdc0d782c6f044d5afa19259aec` |
| `Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaRevisionHistoryView.swift` | `773cd48107bfff8fe35780f5418cd6c9e9c7c3de2813fd7ebde40dc0e587ae45` |

The new read-only Core projection resolves a target from the existing acknowledged comparison presentation and selected pair. It refuses missing, ambiguous, or stale block targets; it preserves the exact UTF-8 bytes of the selected revision ID and block ID. The displayed side must actually exist. It does not issue history calls or mutate the comparison controller, history store, naming form, restore flow, or SDK.

The existing HistoryView renders two borderless actions where appropriate. On activation it rechecks the displayed pair against the current selected and acknowledged pair, and refuses to open while comparison/restoration is busy. Its original preview remains `EditorPageCoordinatorView` with `EditorPageObject(... mode: .version(revisionID), blockId: blockID, usecase: .embedded)`. A fresh UUID is only the presentation identity; it is never used as the native revision ID. Existing ordinary edition/history/recovery previews still pass no block ID.

All seven narrow edits to the original View were reversed in a read-only verification and reproduced the complete pre-change file byte-for-byte, SHA-256 `3dbe7e922ad9e0e91c019b1897cb058a70b006baf4e1207e3d7d35aaec51186f`.

## Original editor contract

The actual original sources were read, including:

- `EditorScreenData.swift`, blob `cc4f57fa88ffcf238be1e93b1dd484924c0c779c`: original `EditorPageObject` initializer accepts both version mode and optional block ID.
- `EditorPageModuleAssembly.swift`, blob `ef26cc9ae9908dcd5abcebd941e6134f01b36c8e`: forwards that block ID into the original page configuration.
- `EditorPageViewModel.swift`, blob `a9dcc890778c978eb79b8757bad42b9438c0d508`: original initial navigation waits for a matching row and uses the original scroll path.
- `EditorPageCoordinatorView.swift`, blob `20fcdcac6496867ee5259d488e9932673ebff78c`: retains the native editor and document session.

These are source-contract observations. They do not establish that every historical block is visible when a native ancestor is folded, or that scrolling and read-only behavior have passed in a mounted app.

## Native qualification actually executed

Sentinel job `job_af92bde3ad00` ran on Mac2 from **2026-12-05 22:56:04.839868 to 22:57:12.536501 UTC**. The host's XCTest console uses another local timezone; the receipt timestamps above are UTC.

Actual toolchain: **Xcode 27.0 (27A266a), Swift 6.4 (swiftlang-6.4.0.34.1), macOS SDK 27.0, arm64**. No toolchain or mirror replacement was made. The real full PinkhaKit package compiled against a clean original TorahInspectorKit checkout at `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`.

```text
/usr/bin/xcrun swift test
  --package-path /Users/m1/builds/pinkha-next-research-255b921a/revision-review/Modules/PinkhaKit
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-revision-review
  --cache-path /Users/m1/caches/pinkha-next-255b921a-revision-review
  --disable-automatic-resolution --jobs 1
  --filter PinkhaRevisionChangeReviewTests
```

**Result: 7 selected XCTest methods passed, 0 failures.** Build completed in 60.82 seconds; selected suite took 0.005 seconds. Those times describe this single component run, not an app or device performance gate.

| Executed method | Covered behavior |
| --- | --- |
| `testEachSideUsesAcknowledgedRevisionAndOriginalBlock` | Exact acknowledged before/after revision and block targeting |
| `testAddedAndRemovedBlocksExposeOnlyExistingSide` | No navigation into a nonexistent side |
| `testMovedAndEmptyTextBlocksRemainReviewable` | Moved and empty-text blocks remain valid targets |
| `testUnknownOrAmbiguousBlockHasNoPreviewTarget` | Missing and duplicate identities refuse navigation |
| `testChangingPairCannotOpenPreviousResult` | A changed selection cannot authorize an old result |
| `testCancelledFailedAndLateResultsCannotAuthorizePreview` | Cancelled, failed, and late results confer no preview authority |
| `testPreviewTargetPreservesExactRevisionAndBlockBytes` | Opaque ID bytes are retained without Unicode normalization |

The tests use production comparison/presentation values with controlled text fixtures. Unicode test IDs verify the projection's byte-preserving behavior; they do not assert that the native engine accepts those fixture IDs.

The exact HistoryView separately passed `swiftc -frontend -parse`, exit 0. **This is syntax checking only, not App typechecking or UI execution.**

The complete pre/post manifest contains **230 identical source inputs**. Original package manifest, resolved pin, and mirror absence were unchanged. Git status remained clean. Postflight process inspection succeeded and found no native compiler or test process; the owned lane was released. The original unrelated deprecation/sendable warnings remain visible in the full log.

## Resource and ownership admission

The implementation followed a fresh Asana, Heartbeat, GitHub, and server audit. The current historical View matched the explicit restore handoff source `8af9348fda329ee8a21a6c9f47bb30b6a2d84c65` byte-for-byte; older dirty fixtures and other owners' producer/controller work were preserved.

The native run used a new private source/cache and no simulator. Immediately before dispatch, the actual m1 UID had 2304 of 2666 process slots, memory-pressure output reported 45% free, and the disk reported 78,864,130,048 bytes free. The runner admitted a combined estimate for this jobs-1 component run and PDF's separately owned warm-cache job, while retaining original SDK and OS reserves. It did not modify or clean another agent's repository, cache, job, or lock.

## Sealed evidence

Local immutable packet, sealed and fully re-opened on **2026-12-05 23:03:30.895778 UTC**:

`/Users/m1/builds/pinkha-next-research-255b921a/revision-review-native/revision-review-9a9b120-evidence.tar.gz`

- Size: **7,861,319 bytes**.
- SHA-256: `36d4831e628fa3a216f060b6cf9df3bf510a7dc92cff25c6ef540b90162743fc`.
- **694 regular members**, every member's size and hash independently checked after reopening.
- Includes all 230 manifested source inputs, all **417 tracked original fc4 dependency files**, the actual full XCTest bundle, command runner, logs, before/after manifests, and receipt.
- Actual binary: **24,159,664 bytes**, SHA-256 `bc93a1d67521c9dc559d7fa614181fb5140f22ae4ccbbf31bc044ea5bcc1f8ea`.
- Test log SHA-256: `ef6f6e58c03d78d8103bf4374b30701849612eef109b8ae0cf10497f2675b783`.
- Runner SHA-256: `d2ef84ac933c4fe992d5b263f8d6ea9153b3a260d47116aea96581eba926e0fc`.
- Receipt SHA-256: `f6cf54832d152a8a5f655030ac8fc2e3862625e9a500cb53f083a8943a869436`.
- Source manifest SHA-256: `933c20edcc322c71f0caedfbff86e01a21c179ef74a02d1b8866d544bc54ee37`.
- Packet manifest SHA-256: `0ab2f93c81b0898ef67e288eeaa0a00d5ce8af989d65f88f857890a55dbce4c8`.

This document records the local verified packet. Encrypted remote PUT/GET is a separate parent-owned operation and is not claimed here.

## Acceptance still open

This feature's source and seven component tests are qualified. Original mounted historical-editor navigation, text selection, Hebrew/RTL layout, VoiceOver, keyboard, nested-fold visibility, iPhone/iPad behavior, historical permissions, and restore interactions remain **NOT RUN by this change**.

The actual existing `PinkhaAuthoringAcceptanceUITests.swift` source (blob `cdfbad7cfbeea6412b65f84503047b51f1c038ab`) contains six methods covering basket/question relaunch, reference consent, footnote undo, Quick Capture, export/share, and read-only lock. It contains no revision-history method, so those six gates cannot be presented as acceptance of this workflow.

IDEA 07 and the project remain open. Native history/save/restore producers and canonical persistence retain their existing owners.
