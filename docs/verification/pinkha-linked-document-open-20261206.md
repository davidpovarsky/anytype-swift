# Direct linked-document opening from the original sidebar

## Source and scope

- Source: `f91bbcf8a3b12738971c7cc5684be16a71073cee`.
- Exact parent: `d480a3780bf1aaf05bae7bac48469653f0699806`, the current root cohort at allocation, including the accepted question-linked-source and URL work.
- Branch: `codex/chatgpt-wave15-next-linked-document-open-20261206`.
- Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`.
- Actual worker: `agent-30674a23edc04dc3b3771c6d255c64dd`; Heartbeat run `chat-b7578f4c020e43849da5337f9fd906ab`.
- Existing Asana task: [original Links sidebar](https://app.asana.com/0/1219604672449660/1221174774131210); scope claim `1221196791867547`. Parent integration journal `1221195729950908`.
- Source published by normal push and independently read through the GitHub connector. The remote branch and clean local worktree matched at 2026-12-06 01:01:56 UTC.

The seven-path change adds a usable direct-open action to the original Links facet. The existing primary row action continues to reveal the original link block. The new, separate button opens the linked document through the original native route. It is wired in both the inline editor host and the original tools sheet.

The implementation is restricted to original `BaseDocument` contexts. Prepared/managed routes remain unsupported by the original `EditorRouter`; no replacement route, document, owner or authorization is created. None of the SDK, Heart, Journal, source providers, T5 producers, original router or original context implementations changed.

## Behavior

The sidebar projection retains each original link block ID and its exact target object ID. Repeated links to one target remain separate rows in source order. Equality compares identity bytes, so a retarget to a canonically equivalent but byte-different string cannot be hidden behind identical titles.

At the actual action, the current sidebar entry and original native context must still match. The request captures the original block ID, target object ID and the cached target's actual Space ID. It does not construct a page destination from a title or infer a target Space from the source document.

For the compact overlay, opening waits for the real SwiftUI dismissal callback. The tools sheet uses its existing `performAfterDismiss` completion. The already uncovered inline sidebar can proceed directly. On execution, the request:

1. Revalidates the original account, document, Space, editor/model, actual window, original write-owner identity and document lifetime through the unchanged `PinkhaNativeBlockNavigation.Context`.
2. Obtains a fresh uncovered presentation context; an active/reserved Inspector or a different covering presentation is refused.
3. Traverses the actual native hierarchy again and validates the original reachable block path.
4. Requires the selected block to still be a link to the same exact target, and requires current cached target details to retain the exact target object and Space bytes.
5. Refuses a deleted target. Archived targets remain allowed, matching `BlockLinkViewModel.didSelectRowInTableView`.
6. Builds the current original `BlockLinkState` and passes its `screenData` to the unchanged `EditorRouter.showEditorScreen(data:)`. Layout and metadata updates therefore use the original page/list/type/chat/discussion/media/bookmark routing.
7. Consumes the request once. No timed retry or alternate navigation is introduced.

The original router itself schedules its own MainActor task. A call to it is a navigation request, not proof that UIKit actually displayed the destination. Mounted acceptance remains separate.

All nine pre-existing host clearing sites now also clear the new pending request: competing tools/navigation/association/backlink actions, Inspector presentation and detachment retain their existing behavior. The capture/export hooks and the footnote feed remain intact.

Empty, uncached and deleted link targets retain their existing visible status and reveal action. Their direct-open button is disabled. Failures during an actual request are reported through the existing sidebar/native error presentation. No target fetch or new subscription is added.

## Ownership and provenance

The original Links implementation was explicitly handed off as `ac7434d617b8ac30bb394e43088db063af3d2cff`, with qualification `e92aaa3a59d4a6a0b5930c6c8fe15cbe08769454`. Its original action reveals the block, so direct destination opening is a separate missing workflow.

The image capture task's reservation and its explicit `04d48b2853721eb20d10730f59e95a3a4c0865cd` handoff were reread. That scope is the native export snapshot/image helper/tests, not the Host or Coordinator navigation paths. Root confirmed no current writes to those entry points.

Ownership was checked across Asana, current Heartbeat, GitHub and actual server worktrees. At 00:33 UTC the exact seven paths were clean in 30 relevant Mac2 worktrees, 20 Mac1 worktrees and 30 existing GCP worktrees. The targeted refresh at 00:51:57–00:52:36 UTC again found no scoped dirty/index/untracked paths. Historical materialization Git roots with no valid HEAD were recorded as read errors, not called successful reads. The 65 absent GCP registrations were not pruned. Old worktrees, source artifacts and original producer reservations were preserved.

Only an owned Mac2 worktree was created:
`/Users/m1/builds/pinkha-next-research-255b921a/linked-document-open`.

The first creation controller `job_b2ce28704a72` stopped at its clean-index assertion. The new `--no-checkout` worktree had no populated index and contained only its `.git` pointer. After verifying that exact state and base, `git read-tree -mu HEAD` initialized only this new worktree. Recovery `job_320c068fea9c` completed with a clean index at 00:54:48 UTC. The original failure, empty-index status and recovery are retained. A separate bounded source inspection timed out and a Sentinel call returned an internal error; neither is represented as a product test.

No GCP source/build copy, Windows dependency, owner takeover, existing worktree reset, force push, test weakening or dependency substitution occurred.

## Actual verification

Mac2 hostname: `b9c3396a-d75c-4700-870e-9cb7387c97ae`.

Actual toolchain:

- Xcode 27.0, build 27A266a.
- Apple Swift 6.4, `swiftlang-6.4.0.34.1`, Clang `2100.3.34.1`.
- Native tool target `arm64-apple-macosx27.0.0`.
- Active SDK path `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`.

Controller `job_c0ad52f3df61` ran 2026-12-06 01:00:58.936467–01:01:00.133449 UTC. Each of the seven exact Swift files passed:

```text
/usr/bin/xcrun swiftc -frontend -parse <absolute source path>
```

All seven source SHA-256 values were identical before and after. All seven per-file grammar commands returned 0 with empty diagnostics. This is syntax verification only. Imports were not typechecked; no XCTest binary was built or executed. The actual memory read showed 51% free, and the bounded sequential parse required no new build cache or simulator.

Grammar receipt SHA-256:
`59758aff0c62e9951f285719fbcafb0f626bb01aaaf0bb7ea8b939874815dfc3`.

`git diff --check` passed. The source commit contains exactly the seven authorized paths, 402 inserted and 28 removed lines. The six previous sidebar fixture methods and their original fixture helper are byte-identical; two new methods were appended. Root independently reviewed the new request and existing Context/Host/Coordinator/BlockLinkState/EditorRouter and reported source CLEAR for this bounded route.

### Source hashes

| Path | SHA-256 |
| --- | --- |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeLinkedDocument.swift` | `db4a0ed646cb57d4d6d56d210306500a63a81cc013243089e4162d274b107436` |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift` | `d44d86025ac7c8ebc3c782d4383f6369314575d0384b384fecb5e157ad24087f` |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeSidebarItems.swift` | `f6b1f9a19a44adb91c52ae7bf5f50d3e557566eec9ede99ac316244f7888e5dc` |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringNativeHost.swift` | `213fd3af9bbe3a7bbdd787b3e55244fe375732b06bce1f379547193d66192e88` |
| `Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift` | `915797fe3b6c0bf684d35c745e0d679db8fab02419d9a9690db489283fa02027` |
| `AnyTypeTests/Pinkha/PinkhaNativeSidebarItemsTests.swift` | `07228160ac5db0f9a9e05f175ce8747a866ffae0200fd21c14cde4ec939ca4c8` |
| `AnyTypeTests/Pinkha/PinkhaNativeLinkedDocumentTests.swift` | `3c6ae9dd93b3a9a26ea53df91f7f96124b25ddb52bebb121fb6bdc1384dae353` |

### New App tests prepared, not executed

`PinkhaNativeLinkedDocumentTests` adds eight cases using actual App/Services model types and production selection code:

- Original page, list, type, chat and discussion destinations remain distinct.
- Archived targets remain openable; deletion refuses both initial and later actions.
- Initial block/target identities must match the displayed row.
- Removed, retargeted and type-changed blocks cannot open the old destination.
- Metadata and layout can refresh while the captured target Space remains fixed.
- Canonically equivalent but byte-different block, target and Space IDs are rejected.
- Missing/empty target metadata does not invent a route.
- Repeated targets retain separate original link-block identity.

`PinkhaNativeSidebarItemsTests` adds two cases for retained target IDs/open eligibility and unchanged-title/Unicode retargeting.

The existing synchronized App and test source groups were inspected at project blob `88772019f5aa881432cc6b1bea1fc4bb2a63c108`; no project-file or target membership override was introduced.

| Gate | Status |
| --- | --- |
| Exact-source grammar, seven Swift files | PASS |
| Scope, before/after hashes, clean source publication | PASS |
| Independent root source review | CLEAR |
| Ten new App methods | NOT_RUN |
| Six previous App fixture methods in this cohort | NOT_RUN; source preserved, no replay claimed |
| Whole App typecheck / original SDK-qualified build | NOT_RUN |
| Mounted inline/overlay/tools navigation and actual destination presentation | NOT_RUN |
| Runtime account/Space/window/owner/Inspector changes during dismissal | NOT_RUN |
| Keyboard, VoiceOver, RTL, Dynamic Type, iPhone/iPad | NOT_RUN |
| Prepared/managed navigation through this action | UNSUPPORTED by the original route |
| TestFlight / product completion | NOT_ACCEPTED by this source-only handoff |

The App fixture methods do not by themselves cover real owner/window/presentation lifetimes. Their future execution must use the genuine original App graph and be coordinated with its owner. No replacement Core package, mocked SDK or fake mounted test was created.

## Sealed evidence

The full source/grammar/ownership packet was sealed and reopened at 2026-12-06T01:05:31.821002+00:00:

`/Users/m1/builds/pinkha-next-research-255b921a/linked-document-open-evidence/linked-document-open-f91bbcf-evidence.tar.gz`

- Bytes: 443000.
- SHA-256: `9d39115eaf042bbd119a430de8f2599ea69e921c104d71dc6c3bc892c1c62ca7`.
- Regular members: 59; no symlinks/hardlinks.
- Manifest SHA-256: `9a39bfe36bb4ac2c0f29c7a20789222390bc6095d5f4d5ab090d1e15b253599b`.
- All members independently reread and byte/hash-verified.

It contains seven actual grammar inputs, five pre-change source files, eleven original contract/project files, full grammar controller/logs, source publication, exact ownership and Asana/HB receipts, and preparation failure/recovery evidence. It contains no native XCTest binary because no such execution occurred for this scope. Root owns encrypted archive collection and will provide the separate actual PUT/GET receipt; this document does not assert one for the new packet.

The Links task and wider Sidebar/Stage3/IDEA acceptance remain open. Work continues across the full project; the next completed Asana scan found 145 tasks with 96 open and reread all nine original idea children.
