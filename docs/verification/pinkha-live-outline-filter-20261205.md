# Live outline heading filter — exact source and component receipt

Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`  
Worker: `agent-30674a23edc04dc3b3771c6d255c64dd`  
Heartbeat run: `chat-b7578f4c020e43849da5337f9fd906ab`  
Repository: `davidpovarsky/anytype-swift`  
Task: https://app.asana.com/0/0/1220172423938123  
Root execution journal: https://app.asana.com/0/0/1221195729950908

## Source delivered

Implementation commit: **`87c953b9b0f0ab9822a47894723040c3cea16a26`**.  
Branch: `codex/chatgpt-wave15-next-outline-filter-20261205`.  
Parent: `e804567838c63b15b803f7fc78b400f9e90bf084`, the separately qualified related-document navigation source. The new branch preserves the accepted comparison, recognition, basket and shared source lineage. No reset to an older source or force push was used.

The original Sidebar now offers live heading filtering in Hebrew and English. Matches retain their original ancestors, hierarchy, literal titles, order and byte identities. A match inside a collapsed outline can be found without changing saved outline collapse preferences. The original native chapter fold and navigation handlers remain authoritative: an editor-hidden block still requires the original chapter to be opened.

The UI adds a filter field, clear action, match count and no-match state. Context ancestors remain navigable original rows and use secondary foreground. Keyboard navigation and the VoiceOver rotor use the displayed original row order. This source preserves the original native chapter context menu, current-document authorization/lifetime guards, search service, live sync subscription and editor layout.

The new Core projection is transient and read-only. It uses Foundation case/diacritic-insensitive title matching, while preserving original title and identifier bytes. Matching identities are stored as `Data`, so lookup does not normalize them. The ancestor walk is bounded by the original four heading levels. It creates no document index, new publisher, document copy, metadata schema or producer.

The ordinary outline continues to reuse its existing visible rows. Active filter results rebuild from the original live outline; content updates that leave the outline unchanged avoid recomputing them. Filtered scroll position is transient and separate from the existing saved unfiltered anchor. Scroll callbacks carry their displayed query, preventing a callback from a previous query from overwriting the saved ordinary anchor. Clearing the filter restores the original collapsed rows and existing scroll preference.

## Exact implementation scope

| File | SHA-256 |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentOutlineFilter.swift` | `a26e5ee0b9c9216213bba9ba10662eb85ed40fbe45de13feaae080e52eb224b2` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Navigation/PinkhaDocumentOutlineFilterTests.swift` | `c47e6f2acf5435265183be286e1f37a566e5786cf1652906b442573b7e8cc7dd` |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift` | `075f2a12074b58ccefe5331939583ec72b7a4727b7fe060c91fdb60c2868fc32` |

Original `PinkhaDocumentOutline`, Sidebar preferences, the native coalesced update publisher, SearchWithMeta, block traversal, original navigation/authorization and native chapter mutations are unchanged. The prior Sidebar source was blob `c9fac9228a313a2a2bb4b59f7a45729247230229` / SHA-256 `774787cd8f8d605291cd09a9499ec62a914353dbcca08e0084937d4edddcfdb1`.

Before allocation, the current Asana Sidebar and original handoffs, Heartbeat, GitHub source and server worktrees were inspected. The corrected GCP Git worktree census checked 95 real worktrees without scoped dirt or errors; its separate bare mirror is not a working tree. The earlier broad filesystem attempt timed out and is not counted as a completed audit. Ten relevant Mac2 source locations were checked: three Git roots were clean; seven retained non-Git source copies matched explicit historical handed Git blobs. Neither new helper nor test path existed. A bounded Mac1 source inventory found no competing Sidebar file in the inspected sparse roots. Historical reservations were resolved through exact source/handoff identity, not elapsed time. Allocation is recorded as Asana comment `1221196137044508`.

## Native component execution

**7 of 7 selected XCTest methods passed, 0 failures.**

Sentinel job: `job_ff22e4a101a8`.  
Exact source: `87c953b9b0f0ab9822a47894723040c3cea16a26`.  
UTC start/end: `2026-12-05T22:30:25.256672+00:00` → `2026-12-05T22:31:40.921400+00:00`.  
Build: 69.29 seconds. Selected suite: 0.062 seconds.  
Host: original Mac1, user `m1`, hostname `109bcd84-6a7a-475f-9c53-0cf427912d04`.  
Toolchain: Apple Swift 6.4 (`swiftlang-6.4.0.34.1`), Xcode 27.0 (`27A266a`), arm64 macOS 27.  
Original package dependency: clean `TorahInspectorKit` checkout at **`fc4b0aca347e6ad9f9172231b3f06d0fba184fea`**.

The entire original PinkhaKit package and tests were compiled. Only the following seven new methods were selected for execution; compiling existing tests is not a claim that they were rerun:

1. `testClearingQueryRestoresOriginalCollapsedOutline`
2. `testHiddenMatchesKeepOnlyTheirOriginalAncestorsAndExactRows`
3. `testMatchingAParentDoesNotInventMatchesInItsChildren`
4. `testHebrewAndLatinMatchingRetainsLiteralTitleAndIdentityBytes`
5. `testLiveRenameMoveAndRemovalUseCurrentOriginalHierarchy`
6. `testNoMatchAndRetiredOutlineRemainEmpty`
7. `testTenThousandHeadingsRetainOrderedFourLevelContext`

The last test measured one local Debug projection of 10,000 headings at **0.041844964027404785 seconds**. This diagnostic has no timing threshold and is not an iPad/iPhone or release latency acceptance result.

Exact command:

```text
/usr/bin/xcrun swift test
  --package-path /Users/m1/builds/pinkha-next-255b921a/outline-filter-native-source/Modules/PinkhaKit
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-outline-filter
  --cache-path /Users/m1/caches/pinkha-next-255b921a-outline-filter
  --disable-automatic-resolution
  --jobs 1
  --filter PinkhaDocumentOutlineFilterTests
```

All **228 source inputs** were hashed before and after and remained identical. Original `Package.swift` and `Package.resolved` were unchanged. Both repository/package mirror configuration paths remained absent. The detached source remained clean. No stubs, substituted dependency, source reduction, alternate module or weakened old assertion was used.

The exact changed original Sidebar also passed:

```text
/usr/bin/xcrun swiftc -frontend -parse
  /Users/m1/builds/pinkha-next-255b921a/outline-filter-native-source/Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift
```

That exit0 is syntax evidence only. It does not typecheck the mounted App or prove its layout, keyboard, VoiceOver, RTL, scrolling or lifecycle behavior.

## Routing and resource admission

Execution used the existing verified GCP Sentinel → `sudo -n -u ubuntu -H ssh` → `scaleway-mac` route, with `BatchMode=yes`, `StrictHostKeyChecking=yes` and `ConnectTimeout=5`. The actual remote user and hostname were asserted. No trust, key, SSH configuration or authentication changes were made.

Fresh admission found 42% memory free, 16GiB physical memory, at least437 process slots below the actual3500 per-user ceiling (4000 global), no Swift/Clang compiler, and59.9GB free disk. The prior same-package isolated cache was measured274,292KiB plus1,804KiB downloads. A512MiB additional cache estimate preserved the original SDK24GiB and OS2GiB reservations. Actual start recorded40% memory free,64,427,094,016B free,3068 total processes and the unrelated Cherri test-without-building process. It did not assert that the host was globally idle or terminate any foreign process.

Own cache/worktree and jobs1 required no simulator. The original `mac-storage plan` succeeded with job key `f361591e97735a6817d9bbe1` and workspace lock key `c1180f2c69b51bbcfe7d1da3`. A preceding `plan --json` consultation returned2 because the installed CLI does not accept that flag; the documented command without the flag was then used. The installed build wrapper accepts Xcodebuild arguments, so the unchanged SwiftPM command was dispatched directly, as in the prior qualified component lane. No wrapper or policy was altered.

Full command-name plus argument postflight, and the separate sealing postflight, found no owned native compiler/test process remaining. The actual existing Cherri test-without-building PID40182 was preserved and identified separately.

## Sealed evidence and original artifacts

Packet:

```text
/Users/m1/builds/pinkha-next-255b921a/outline-filter-native/outline-filter-87c953b-evidence.tar.gz
```

- Size: **6,752,931 bytes**
- SHA-256: **`558356a26c3e510d7627ab32584485b3c01ef4f5fee7deb9072e5f6a53758163`**
- 276 regular members; every member was reopened and checked against its byte count and SHA-256.
- Sealed at `2026-12-05T22:33:06.315607+00:00`.
- Includes all228 inputs, actual full XCTest bundle, original runner, native/grammar logs, pre/post source manifests and receipts. It is a source-bound component evidence packet, not a standalone App distribution.
- Packet manifest SHA-256: `3f89e51e34044cce48111a6765a249136e63441ee174ac2e2d3beee60c5c494e`.

Actual retained native binary:

```text
/Users/m1/caches/DerivedData/pinkha-next-255b921a-outline-filter/out/Products/Debug/PinkhaKitTests.xctest/Contents/MacOS/PinkhaKitTests
```

- Size: **24,044,944 bytes**
- SHA-256: **`f355435612cbc8efa999b2bee9b9bbe2a35e52637820ac73412715b2b9ce9944`**

Other hashes:

| Artifact | SHA-256 |
| --- | --- |
| Native test log | `f882c66a43cc558ed892c4da4bc16d47db86fa61bd0a4bf2ca90b9c477a8d5a8` |
| Runner | `6aa108e07c1e1236a29425bccf35b5e68780686a901560922c189b5a914b3f58` |
| Receipt | `95ecba916b6524b710122d6eab79ff1575948b52f1d1c8d6d87ee9c0c8045d6b` |
| Source manifest | `4406e7d2fb9b670dc39508f95375f82b2ad07d2805bc672f33147eb97d15209a` |

Originals remain in the owned source/cache/evidence locations. Root owns integration and encrypted archive intake. This receipt does not claim a remote PUT/GET for this packet.

## Acceptance still required

The original mounted App must still qualify filter typing/clearing, restored scroll/collapse state, live edits/rename/move/delete, current document/window transitions, Hebrew/RTL, keyboard focus, VoiceOver and original folded-chapter navigation on the intended devices. The component tests directly validate the Core projection; the separate Sidebar grammar parse validates syntax only. Full App typecheck, native UI/device acceptance, release, persistence and multi-client claims are not made. The broad Sidebar and project tasks remain open.
