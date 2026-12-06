# Source → questions in the current document — 2026-12-06

## Result and boundary

Source commit **12c7d109b7bec0f981b20f1ecbd91c3b02a23104** implements a real study-workspace action: review the questions associated with a collected canonical source, distinguish document/block/marked-excerpt scope, then use the existing full question/resolution view or original document navigation.

The actual full-package native gate ran **7 XCTest methods, 7 PASS, zero failures**, using the original PinkhaKit package and clean TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. The initial evidence-controller exit is separately **FAIL (1)** because its new test-name parser did not accept the Objective-C closing bracket. The raw controller, false receipt, unchanged source, successful child test log and separate exact-name reconciliation are all retained. No tests were rerun or weakened to reconcile that reporting defect.

**App typecheck, mounted UI, iPad/iPhone, RTL/VoiceOver interaction, genuine SDK/native-datastore behavior, sync, and release acceptance remain NOT_RUN for this feature.** IDEA06 and the wider project remain open.

- Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`
- Agent: `agent-30674a23edc04dc3b3771c6d255c64dd`
- Heartbeat run: `chat-b7578f4c020e43849da5337f9fd906ab`
- Parent source: `a47fef8a33725a6fc661a861f49bd367dd5a5e3b`
- Isolated branch: `codex/chatgpt-wave15-next-source-questions-20261206`
- Worktree: `/Users/m1/builds/pinkha-next-research-255b921a/collected-source-questions`
- Asana scope: [IDEA06](https://app.asana.com/0/0/1219881052322677), claim `1221197087124426`; root journal `1221195729950908`.

## Product behavior

The existing basket context menu and accessibility actions now offer “Questions linked to source in this document.” The sheet shows the original source title and canonical reference, each matching question's kind and actual open/resolved state, and the reason it matches:

- A document-wide reference applies to every current question in that document. This includes the existing root-context relation created by original basket collection; the UI explicitly describes this meaning.
- A block reference applies only to questions at that exact native block.
- A semantic reference applies only to the same original marked-excerpt anchor. It never falls back to the whole document.

The result preserves the original question order and shows a question once even if multiple records/scopes match. It includes resolved questions and is independent of the board's transient text/topic/kind filters. Full question/resolution review uses `PinkhaResearchQuestionReviewView`; location navigation uses the unchanged `model.openQuestion` route.

The current original association supplier remains `readQuestionTopics`: it already returns the complete canonical record snapshot despite its historical name. No query, relationship producer, persisted index, source reader, SDK, editor, mutation, or repository implementation was added.

## Identity, authorization and lifetime

Only original `.ref` records with byte-exact provider and canonical key can match. Display labels, external IDs, equivalent Unicode spellings and textual similarity are not fallbacks. The original `TorahAssociationInspectorSelection.resolve` validates selected-source and matching-record semantics. The full selected capture, including UUID, excerpt, source context/edition, provenance and unknown association fields, is retained in a sorted-key encoded witness.

Original storage identity is block target plus item ID, using UTF-8 bytes. Duplicate keys are counted across every association kind, so a conflicting topic or different reference cannot authorize first-wins data. Malformed, future or ambiguous relevant records are unavailable; an incomplete result does not become a falsely accepted empty set.

The original anchor contract was independently read at the exact source: `PinkhaSemanticTextAnchor.belongsTo` compares space/object UTF-8 bytes; custom equality also checks version and UUID; custom hashing combines version/UUID plus `Data(spaceID.utf8)` and `Data(objectID.utf8)`. File SHA256: `c083116d4ea6cecb309a7deb350e68a6dc23d0439a852936cba3e4d7290c516f`. The new sets use this original contract.

The original native-owner read envelope authorizes actual source and question metadata reads before and after the existing association supplier. Both the unique selected capture and the complete accepted question snapshot must still match. Action-time reads repeat these checks and verify the full original relevant-record payload set. Unlinking, retargeting, changed metadata/role, changed question content, recapture or snapshot retirement cannot open a stale row.

The sheet's request generation, cancellation and exact repository access-change notification invalidate pending results and navigation synchronously. An unavailable/cancelled read remains distinct from an authorized empty result. The original Coordinator dismissal/navigation and its own authorization remain unchanged.

## Exact source scope

| Path | Change | SHA256 |
|---|---|---|
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSourceQuestions.swift` | New transient projection and presentation read lifetime | `24b8e1c281cb16a0ced2140d7b999c5508dd2beeae3f95f5e46a758ddeb9c1c5` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionsTests.swift` | Seven focused native methods | `a15b80074244261632f3cbfa2c42e7e67955500f8e67855209aa297808ec6d7f` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceQuestionsView.swift` | New read-only drill-down sheet | `180b05c84f64b2e1be692b8010df3efd1a8ede2d71954a80bdc3241e960cb3e2` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | 45 added lines reusing original reads/owner | `f16a62f3d79a577eedc7ac20004b821693d886fd53b623bce737006f834f3a8b` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | 13 added lines for action/accessibility/sheet | `fbd3ce65a1cb531f1d5bb8cdefe851cf95d28734ff22b1c535d970e44e73da58` |

No existing lines were removed. The five-file change is 822 added lines. Normal push and immutable source readback were confirmed at 01:28:50 UTC; the worktree remained clean.

## Ownership and real execution

Before allocation, all nine IDEA tasks, the project inventory (145 tasks, 96 open at that observation), current Heartbeat, GitHub source and actual server worktrees were read. The exact five-path audit at 01:12:49–01:12:55 UTC found zero dirty/error results in 31 relevant Mac2 worktrees, 21 Mac1 worktrees and 30 actual GCP worktrees. Sixty-five absent GCP registrations were left untouched. Original basket/board/topic handoffs were explicit; original SDK, T5, global-style, QuickCapture, editor and history producers retained ownership.

Source-only grammar job `job_f7152956b862` parsed all five exact Swift files at 01:28:46–01:28:47 UTC: **5 exit0**, empty diagnostics, stable hashes. Receipt SHA256 `4c08ed1a7ce6953d2ea8173c9efc602284aa0f63994df62c9272da8e241d0a4e`. Parsing is not App typecheck.

Native job `job_d991f5941194` used Mac2, Xcode 27.0 (27A266a), Swift 6.4 (swiftlang-6.4.0.34.1), macOS SDK 27.0, no simulator and one SwiftPM job. The actual child PID was 62631, dispatched 01:33:29 UTC; the native result closed 01:34:51 UTC. The original full package was built; only the seven named methods were selected for execution.

```text
/usr/bin/xcrun swift test
  --package-path /Users/m1/builds/pinkha-next-research-255b921a/collected-source-questions/Modules/PinkhaKit
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-revision-review
  --cache-path /Users/m1/caches/pinkha-next-255b921a-revision-review
  --disable-automatic-resolution --jobs 1
  --filter PinkhaResearchSourceQuestionsTests
```

The original mac-storage plan, exclusive workspace/cache locks and a real PID-bound direct-SwiftPM lease were recorded. The existing wrapper only accepts xcodebuild; it was not represented as having run this SwiftPM command. Actual current owner evidence replaced the obsolete earlier 34.5-GiB forecast: SDK postbuild03 lease `33fe9346526be16ac4d0db13` reserved 12 GiB growth plus 4 GiB shared margin. We preserved that amount, 2 GiB OS margin and a measured warm-cache forecast of at most 512 MiB. Required 19,864,223,744 bytes; actual free 21,974,446,080 bytes, UID headroom645 and37% free-memory observation. Protected SDK pins and all original paths remained untouched.

All **247 input files** (the complete PinkhaKit source/resources/manifest/lock plus three App consumers) and **417 original Kit dependency files** were stable before/after and reread unchanged during binary sealing. Git, Package.resolved and mirror configuration stayed unchanged. No owned native process remained.

## Native methods and performance limits

| Executed method | Result / seconds |
|---|---|
| `testActionTimeResolutionRejectsUnlinkedRetargetedChangedAndRetiredRows` | PASS / 0.006 |
| `testInputRequiresExactCaptureWholeQuestionSnapshotAndScopeWithoutFetchingLegacyEdition` | PASS / 0.001 |
| `testLoadLifetimeDistinguishesEmptyFailureCancellationAndRetiredCompletions` | PASS / 0.002 |
| `testMalformedFutureAndAmbiguousRecordsCannotProduceFalseMembership` | PASS / 0.002 |
| `testOnlyByteExactProviderReferenceAndNativeTargetCanIncludeAQuestion` | PASS / 0.001 |
| `testOriginalCanonicalMembershipPreservesOrderDeduplicatesQuestionsAndExplainsScopes` | PASS / 0.008 |
| `testTwoThousandQuestionsAndRepeatedSourceLinksHaveNoMissingOrExtraCanonicalMatches` | PASS / 0.125 |

XCTest reported 7 tests, zero failures (zero unexpected), total0.145 seconds. The last case uses 2,048 questions and5,120 original association records, then checks complete exact membership under both document-plus-block links and block-only links. Its observed0.125 seconds includes fixture construction, input encoding, both projections and assertions. It is not a comparison baseline, speedup result, App frame-time measurement, provider benchmark or UI acceptance.

The projection builds document/block/semantic membership once and shares full record witnesses using copy-on-write arrays. The current App `activeQuestions` validation re-encodes the complete question snapshot and therefore remains linear in question count. This feature does not claim that body-validation cost has been measured or improved.

The tests execute the actual production projection, models, original canonical payload codec, semantic association decoder and selection resolver with synthetic fixtures. They do not exercise a real SDK datastore or mounted editor.

## Preserved controller failure and reconciliation

The child command exited0 and printed seven actual Objective-C XCTest names such as `test... ]' passed`. The new controller's regex expected the closing quote directly after the method name. It produced an empty method list, set `nativeAcceptance=false`, omitted binary sealing and returned1. That reporting failure is preserved verbatim:

- Original runner SHA256: `eec03ae35981e22321a9980bfc946089c5c532e9d8e4de78707cf9f3030e506f`
- Original false receipt SHA256: `5f332c5f36cb5afa24742e784899978b9161394e3b0afa2edb11bcfbf138429f`
- Original test log SHA256: `1847fad1e66d41495b52d1ac2208de1b581842edda1292a15b3f001d671fd43a`

Separate reconciliation job `job_8c0bf06ca6d8` succeeded at01:37:43 UTC. It matched all seven exact method names from the frozen source to exactly one start and one PASS, required child exit0 and the original zero-failure suite, rechecked every source/dependency input and clean Git, acquired the unchanged private-cache lock, and copied the original actual test bundle. The raw failure/receipt was not rewritten. No source change, test replay, assertion relaxation or invented acceptance was involved.

The sealed bundle contains38 regular files. Actual executable:26,523,104 bytes, SHA256 `69587500505fd4236ca18254165e2075aa8fe62ae537faa943d578ae248fedaf`; full binary manifest SHA256 `4141ecadeac0aa84edd13efc98772333d3254f7c722e23a2bbf08d37d8e42299`.

## Delivery packet

- Mac2 path: `/Users/m1/builds/pinkha-next-research-255b921a/source-questions-native/source-questions-12c7d10-evidence.tar.gz`
- Size: **8,744,017 bytes**
- SHA256: `b669e67cfcbe5cc01b1247a73f0f0d8bfe4976e6f08b0e3990ba486f3ec6d771`
- Manifest SHA256: `45a61719b72975ca7b9e44d45eab7952a4baad07e06f458567bcdd1ae7b4de5e`
- Members: **741 regular files**, zero symlinks/hardlinks, all reread and independently hashed by the seal controller
- Sealed at01:41:19 UTC, job `job_d3aa9ed8806e`
- Includes full247 source inputs, all417 dependency files, actual full test bundle, raw false controller/receipt/log, reconciliation, source publication, original App preimages, grammar receipts, exact ownership snapshots and original-current SDK reservation evidence.
- Originals remain in place. Encrypted archive upload/readback is coordinated by the root separately; no PUT/GET is claimed by this leaf.

## All-nine-idea acceptance map

All nine original IDEA tasks were reread after this component completed. This is a scoped handoff, not a reduction of the broader project to basket work.

| Idea | Existing work / this continuation | Still open or held |
|---|---|---|
| 01 — Source basket | Original collection/context relation, preserved capture/edition, licensed retention, ordering/groups/search; original e013 identity handoff. Next read-only audit: full review of a single retained excerpt after reopen. | Actual cold reopen/offline/drag/insertion/ACL/device acceptance; original writer retained. |
| 02 — Reference recognition | Original consent/selected text/service/save; source45ab occurrence review and seven qualified component methods already handed. | Mounted consent, real service/selection changes, native save/readback, RTL/VoiceOver/device acceptance. |
| 03 — Questions | Original question storage/kinds/filtering; full question/resolution review and confirmed expected-snapshot removal; forward b46 question→source flow. | Real datastore, native save/Undo/reopen and mounted action-time permissions/selection. No user data removed by these tests. |
| 04 — Reference formatting | Original shared formatter and current export display options preserve canonical identity. | Original global/per-document style ownership remains held; strict export acceptance remains with export owners. |
| 05 — Backlinks | Original T5 source query, coverage limits, current actual kind/block/updatedAt navigation and filtering. | Complete T5 scope/permissions/offline/two-client and mounted exact document/anchor opening. |
| 06 — Study board | Original adaptive board and canonical topic→question filter; this12c7 source→question drill-down. | A consistent topic lookup for other documents requires the original T5 topic-capable contract; no topic slug is passed as a source reference. |
| 07 — Revisions | Original bookmarks/names/history comparison/restore; handed9a9 original historical block-preview route with seven component methods. | Actual checkpoint producer/restore and mounted historical editor, anchors/ACL/device acceptance remain original-owner gates. |
| 08 — Quick Capture | Original QuickCaptureService/drafts/share paths and created-object queue; original publication/owner binding retained. | Created-object owner/registration and real triage/offline/recovery remain with original owners. Engine worker's original draft-pointer repair is a separate owned scope. |
| 09 — Two-column comparison | Original real source panes, capture/edition choice, scroll behavior, captured-excerpt insertion; handed text-difference component work. | Mounted source reads, pane/RTL/VoiceOver interactions and durable native insertion. No substitute reader or invented partial-range authority. |

The source→questions feature closes no parent acceptance task by itself. The next allocation must repeat current ownership checks before any edits; original provider, store, SDK and editor owners remain authoritative.
