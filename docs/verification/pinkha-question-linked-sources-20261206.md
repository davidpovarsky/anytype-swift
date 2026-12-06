# Question-linked sources in the original Research workspace

Date: 6 December 2026. All execution times below are UTC.
Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`.
Worker: `agent-30674a23edc04dc3b3771c6d255c64dd`, Heartbeat run `chat-b7578f4c020e43849da5337f9fd906ab`.
Project: **Anytype / Pinkha**. IDEA03 task: `1219878944126260`; parent execution journal: `1221195729950908`.

## Outcome and exact source

Implementation commit: **b46a9f84e6679d603b5031d4aa4860907bcc0aec**.
Branch: `codex/chatgpt-wave15-next-question-sources-20261206`.
Exact accepted parent: **7566a717a1442cf7421ab92ed0b20089c6481e3d**.
The parent contains the separately qualified question full-review/confirmed-removal feature; its tests and packet are not counted again here.

The original question review now displays the actual source links belonging to its document, recorded block or exact semantic anchor. It distinguishes each scope, preserves source quotations, shows original provider/address/edition information, and offers the existing Inspector **Open source** and **Where have I written about this source?** routes. It remains readable without edit permission. No relationship, query service, persistent cache, source provider, SDK, writer or replacement editor was introduced.

Four files changed, 661 insertions; existing code was retained. Normal commit/push and remote SHA readback completed at 00:20:42, with a clean worktree. Independent parent source review is CLEAR, including a follow-up module-ownership check; it is not application typecheck.

| File | SHA-256 at the executed source |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchQuestionSources.swift` | `c71b7f4d380fd2221c34e6964d37317ca12d6d0cceee7175f8c0d20b0c292a3c` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionSourcesTests.swift` | `073b1eedf89994e370ff99741dab789620e0cc688ca23042ebfbd38c1ca57a8c` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | `6368659575e748d945f6efc2cfc686fbaf22569d117f66a27a72393c7a3be377` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionReviewView.swift` | `545f3b008543d462352c2fd89c3f334bd157c6de2356a3f59a94d5674a13f4b7` |

## Original contracts and behavior

The coordinator's existing `readQuestionTopics` supplier already returns complete original `listAssociationRecords` results, with its existing authorization before and after the read. Its name was not treated as a separate topic-only API. The new Model consumer calls that unchanged supplier through the unchanged original `readNative` / `EditorDocumentWriteOwner.performRead` admission. It brackets the association read with fresh `PinkhaResearchRepository.questions()` reads and revalidates the accepted Model snapshot and current native owner afterward.

The Core input retains an immutable reviewed question, the successful question snapshot generation and a sorted original Codable byte witness. Scope, duplicate UUIDs, changed question/resolution/location and Unicode-equivalent but byte-different text cannot reuse the reviewed input. This checks the observations made during those reads; it does not claim cross-client atomicity beyond the original contracts.

The projection consumes only original source records. Document links apply to the question's containing document; legacy block links require its recorded block identifier; semantic links require the original decoded anchor exactly. A malformed or future semantic marker cannot fall back to a document link. Storage-target/item-ID identity is byte-exact and duplicate counts include all association kinds at that target. Identical item IDs at different targets stay separate. The entire original record, unknown fields, source role and source provenance are retained, with no rewritten canonical data.

`TorahAssociationInspectorSelection.resolve` remains the sole source-selection resolver. Exact edition/profile/range information continues through that original resolver. The original display formatter owns labels. Unsupported or ambiguous relevant records are counted as unavailable; a failed read is never presented as an accepted empty result.

A source action performs another authorized current read, verifies the visible record's complete payload against that fresh projection, and checks the presentation generation and original owner before invoking the original navigation closure. Refresh, cancellation, dismissal, the original repository's access-change notification and question-snapshot replacement fence late results. Access invalidation clears the accepted rows synchronously. Beginning removal cancels pending source navigation; the already qualified confirmation/removal flow is preserved.

The original module ownership was inspected in the actual clean pinned checkout `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. All three newly referenced APIs are public members of **TorahInspectorCore**, explicitly imported by the View:

- `Sources/TorahInspectorCore/TorahInspectorRepository.swift`: public repository and public `Notification.Name.torahInspectorRelatedDocumentsAccessDidChange`; SHA-256 `7d04e086565377e9adec95ccbe1fd2bceb0f495a9bd1e128bb792a4e461746d6`.
- `Sources/TorahInspectorCore/TorahRelatedDocumentsAccessError.swift`: public error enum; SHA-256 `0ff22bb5a56ddff0235e7b6c5188c737b110cb2848d7e17dcaefc3ca1d6df2e6`.

No TorahInspectorUI re-export was assumed. This is declaration-level source verification, not application typecheck.

## Ownership and preparation

All nine original idea tasks and the current project inventory were reread before the allocation: 144 tasks, 99 open in that intake. Asana claim `1221196454825677` was published at 00:10:02.363. Existing original topic work was explicitly handed over; the previous basket owner's remaining proposal was read-only basket grouping. Original T5, native editor, Quick Capture, history/storage and Unified Documents producers remained reserved.

The four proposed paths were checked against current Asana, Heartbeat, GitHub and actual server worktrees. GCP's canonical bare inventory had 96 registrations: one bare, 30 existing nonbare worktrees, 65 absent. All 30 real scopes were clean, without pruning absent registrations. The narrowed Mac checks completed at 00:08:17/18: 23 relevant Mac1 worktrees and 29 Mac2 worktrees, all four scoped paths clean, no errors. Two initial broad walks stopped at their directory budget before completing scope inspection and are retained as incomplete, not clean evidence.

The first creation attempt, `job_167ccf27fd51`, refused a 34.5 GiB precondition before any fetch or write. A subsequent measured source-only allocation used the prior sparse worktree's 2,996 KiB footprint with a 64 MiB allowance, preserving 24 GiB for the original SDK and 2 GiB for the OS. This did not change the native-run admission. Worktree creation R2 succeeded at 00:16:10 from exact remote 7566. No existing tree was reset, no owner work was deleted, and no cache or source was created on GCP.

Worktree: `/Users/m1/builds/pinkha-next-research-255b921a/question-sources`, Mac2.
Original shared SDK and other agents' paths were untouched.

## Actual native verification: 7 passed, 0 failed

Controller: **job_a6279c33467f**.
Execution: **00:22:09.160420–00:23:07.822928 UTC**, 58.66 seconds.
Source: exact **b46a9f84e6679d603b5031d4aa4860907bcc0aec**.
Toolchain: **Xcode 27.0 (27A266a), Apple Swift 6.4 (swiftlang-6.4.0.34.1), macOS SDK 27.0, arm64**.
Dependency: clean original **TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea**.

```text
/usr/bin/xcrun swift test
  --package-path /Users/m1/builds/pinkha-next-research-255b921a/question-sources/Modules/PinkhaKit
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-revision-review
  --cache-path /Users/m1/caches/pinkha-next-255b921a-revision-review
  --disable-automatic-resolution --jobs 1
  --filter PinkhaResearchQuestionSourcesTests
```

The full original PinkhaKit package compiled, with its original dependency and manifests. The seven new component cases executed against original codec/selection types and deliberately constructed records; no mock package replaced a production dependency.

| Test | Observed coverage |
| --- | --- |
| `testOriginalCanonicalRecordsKeepOrderScopeQuoteAndExactEdition` | Real canonical codec round-trip, original record order and scopes, source quote, separate target IDs, custom label, edition/profile/range and unknown fields |
| `testOnlyByteExactScopeAndOriginalSemanticAnchorCanMatchQuestion` | UTF-8 scope and IDs, distinct Unicode-equivalent identifiers, exact semantic membership and no document fallback |
| `testMalformedFutureAndAmbiguousRecordsAreUnavailableWithoutFallback` | Invalid/future metadata, block-owned semantic data, changed source identity, duplicate/cross-kind collisions and unrelated records |
| `testActionTimeSelectionRejectsDeletedChangedOrRetargetedOriginalRecord` | Fresh projection refuses deletion, target/payload/role/unknown-field change and ambiguity under a retained ID |
| `testInputRequiresUniqueExactQuestionAndAcceptedSnapshotGeneration` | Missing/duplicate/foreign/current-changed question, resolution/location changes, exact Unicode witness and accepted generation |
| `testLoadStateRequiresCurrentRequestAndDistinguishesAcceptedEmptyRead` | Superseded and repeated responses, input mismatch, accepted empty snapshot |
| `testFailureCancellationAndAccessRetirementRejectLateRows` | Error, cancellation and retirement clear rows and refuse late success/failure |

XCTest reports **7 tests, 0 failures** in 0.008 seconds. Build time was 53.59 seconds; these are local observations on a shared host, not a product-performance guarantee. Original unrelated test compile warnings remain in the log and were not suppressed.

All **235 source inputs and 417 original dependency files** were identical before and after execution. Package manifest, lock and mirror configuration were unchanged; Git and dependency worktrees were clean. Postflight found no native compiler remaining under this worker's source/cache paths. A separate real Hanlin build was observed and left untouched; it did not consume this worker's cache.

Two exact App files were parsed with `swiftc -frontend -parse`: **both exit 0**. These are syntax checks only. They do not execute Model reads, native permissions, SwiftUI presentation or navigation.

Native resource preflight retained the same concrete reserves: 34.5 GiB disk, 200 process slots and 3.5 GiB of the recorded memory fraction. Actual initial disk was 40,952,770,560 B, UID headroom 1,060 and memory free fraction 48%. The worker reused its measured warm cache (282,080 KiB plus 1,808 KiB downloads) with a 512 MiB incremental estimate; it created no cold dependency clone.

The original `mac-storage build` implementation accepts xcodebuild only. Its actual plan was read, and the compatible direct SwiftPM command used exclusive cache/workspace locks and an actual-pid direct-execution lease. The previous question10 source/binary packet `1fe6de53e112495426c046520dfb4575fc18950080c8f9ab39174476ba289d32` was already sealed and independently archived by the parent before cache reuse. That previous ten-test cohort is not reported as rerun.

## Sealed source and binary custody

Packet:

`/Users/m1/builds/pinkha-next-research-255b921a/question-sources-native/question-sources-b46a9f8-evidence.tar.gz`

- Size: **8,167,985 bytes**
- SHA-256: **1841094736ce60bd86e85e9fbac2e3a1ce0dd2e24b4704d691bfb3b829059f5f**
- Sealed and reopened: **00:24:30.951532 UTC**
- **716 regular members individually checked** against the archive manifest; no symlinks
- Includes all 235 source inputs, all 417 tracked original dependency inputs, the whole actual XCTest bundle, command/runner, full log/receipts, before/after manifests, ownership results and the initial refused creation attempt.

| Evidence | SHA-256 |
| --- | --- |
| Packet manifest | `d2d0defca400d316b9eaffb3ac0037042fc42b2fbf3a84d50dcdf0696fe2ba02` |
| Actual XCTest executable, 24,803,296 B | `d296e1f810d807be46e15ec8e83a15201675cc761071e83941344ee0656c73ed` |
| Native log | `94535596eeccd6ff95634048c44f95e8da9928b25e024bc288289b9ce083f9c8` |
| Runner | `65e7c57f6070bfc47c8df0d62ca8657b4de79c001cf370492d119f988dc4913a` |
| Native receipt | `8cd4ae8524358a1f187a89e4bb757881f93f238f4d88509650adf9662ac245ae` |
| Source manifest | `af14e1d248dfa8f7e3bc212f083a9811ce817b927834d6f027ae522a64d8abdc` |
| Dependency manifest | `951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46` |

The parent has the packet path/hash for encrypted Development Archive intake. This document does not claim a new encrypted PUT/GET until that separate receipt exists. Original on-host inputs and packets are retained.

## Product gates left open

**NOT_RUN:** full original App typecheck; mounted read-only question review; real Model/supplier/permission lifecycle; real persisted native datastore readback; Inspector presentation and dismissal from the nested sheet; live provider/edition validation; original related-document route; actual cancellation/access-change behavior in the built App; RTL, VoiceOver, keyboard and iPad/iPhone acceptance.

The native component cases establish their stated projection/codec/state behavior only. They do not establish the production datastore or a cross-client atomic transaction. No user Space was modified, no source text was uploaded to an external service, and no source-provider HTTP request was executed by these checks.

IDEA03 and the broader nine-idea/Workspace tasks remain **OPEN** pending their original product acceptance. Source isolation enables a normal revert of this four-file commit if needed; no destructive rollback was performed. The worker continues the next ownership-safe product gap after this handoff.
