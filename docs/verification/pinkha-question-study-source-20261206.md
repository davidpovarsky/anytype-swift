# Continuous review of the current question working set

Status: source implementation; ten focused Core tests NOT_RUN at this follow-up publication. Initial source c2dc contained nine unchanged methods. App grammar parses are source checks, not App typecheck or mounted acceptance.

Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`  
Agent: `agent-30674a23edc04dc3b3771c6d255c64dd`  
Heartbeat run: `chat-b7578f4c020e43849da5337f9fd906ab`  
Asana IDEA03: `1219878944126260`; IDEA06: `1219881052322677`; claim `1221198642193193` (2026-12-06 07:50:17 UTC).  
Exact integration base: `e6a6a05fded712e37f7d72f60434b554123c5bb7`.  
Branch: `codex/chatgpt-wave15-next-question-study-20261206`.

## Product gap and implemented user flow

The original full question reader already displays the complete question, resolution, original linked sources and confirmed removal. The existing workspace row separately supplies edit and document navigation. The new consumer adds “Review displayed questions” and “Review from this question”, previous/next, original document location and a return through the unchanged original editor.

The working set contains only the ordered, filtered questions visible in this document at capture. It is not a global question index. Topic loading cannot authorize a partial or apparently empty captured set. Refresh reconciles the same captured IDs and order against a fresh original read; newly created questions are not silently appended. Missing questions retain their last accepted text for review, with open/edit unavailable and explicit missing-state text.

The existing `PinkhaResearchQuestionReviewView` remains the complete reader and the only NavigationStack in the study sheet. Its standalone initializer/behavior is preserved by optional controls. The unchanged `PinkhaResearchQuestionEditor` in `PinkhaResearchEditors.swift` (blob `97757a32900d3524f98e7da69949cb96b9542837`) still owns drafts, submission identity, original save, durable acknowledgement and failure/uncertainty handling.

## State and original authority

| Event | Required evidence | Result |
|---|---|---|
| Start review | Current native owner, accepted question generation, available original topic projection if filtered | Capture exact ordered original question payloads |
| Previous / Next | Same session, scope and generation; original full source and target witnesses before/after a fresh authorized native read | Change the selected entry once |
| Open location | Same checks as navigation | Invoke the existing `model.openQuestion` route |
| Edit intent | Same read checks plus current native edit permission | Hide only this review presentation |
| Actual review onDismiss | Matching presentation/session; second fresh native read and full witness check; current edit permission | Present the unchanged original editor once |
| Interactive close during pending intent | Immediate retirement of that action generation | Late completion cannot open the editor |
| Actual editor onDismiss | Matching editor/session token | Reload original metadata; no save-success inference |
| Reconcile | New accepted native snapshot, exact scope, unambiguous captured IDs | Refresh original values; preserve captured membership and order |
| Failure / uncertain read | Retire current target admission | Retain text and require refresh before further navigation/edit |
| Owner/access/workspace retirement | Synchronous state retirement and owned-task cancellation | No late read, dismissal or editor callback reopens the review |

The full question witness is the existing `PinkhaResearchQuestionSources.Input`, not a new persisted schema. Scope strings use UTF-8 identity. SwiftUI body uses the accepted generation/owner guard, without re-encoding the working set. Native reads use the original repository and `EditorDocumentWriteOwner.performRead`; no alternate editor, store, producer, acknowledgement or provider is introduced.

## Exclusive six-path scope

- `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchQuestionStudy.swift`
- `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyTests.swift`
- `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionStudyView.swift`
- `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionReviewView.swift`
- `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift`
- `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift`

The original editor, repository, native owner, Coordinator/Host, T5/provider, SDK, stored schema and all existing package pins are unchanged. The existing Drop11 source, source-comparison Find and latest integrated export work are preserved.

## Ownership / source evidence

Before claim, the fresh exact-path inventory covered Mac1 73 actual worktrees / 26 Git common directories; Mac2 50 / 37; GCP 30 actual worktrees / 1 common directory. All six paths had zero dirty/index/untracked conflicts and zero read errors. Sixty-five absent GCP worktree registrations remain UNKNOWN, not an owner-release claim. The fresh Heartbeat inventory contained 358 related records and no exact-path competing implementation reservation. GitHub question/study/research branch searches were paginated to completion; no matching open Pinkha PR was found. All nine IDEA parents and all 34 current children were reread.

The isolated source preparation on Mac1 at 07:54:55 UTC verified the actual base and exact preimages:
- QuestionReviewView: `9d5c88969805f8b6fd1fdd0e57404c78042bb445`
- WorkspaceModel: `7898fa73eb9a7d89ccc31b93f1a066d04a76cd47`
- WorkspaceView: `40b2afb0699264d87a3cc3f605a600ee1db37b20`

The three new paths were absent at the base. Root AGENTS and upstream-integrity policy were read; no nested relevant AGENTS exists. All product changes are downstream Pinkha consumer/Core paths under the user's standing implementation authorization.

Local source/audit custody: `/Users/m1/builds/pinkha-next-255b921a/question-study-intake`. This source-only preparation allocated 64 MiB, not a native build or simulator reservation.

## Acceptance boundaries

Nine focused tests cover the actual original board filter/order and Hebrew full text; original full-payload field changes; byte-distinct scope and ambiguous IDs; navigation failure/retirement; real-dismissal state admission; editor cancellation versus refreshed persisted values; removed/restored records; failed/duplicate/foreign refreshes and new epochs; and all 2,048 ordered positions. They test the production transient Core state and original model/witness types. They do not execute the App controller, repository RPC, UI sheet lifecycle, native editor, keyboard or device.

The six changed/new Swift files parse on the real Mac toolchain. The original Anytype project uses its synchronized Sources group; the new consumer remains within that group without a project mutation. App typecheck, actual mounted previous/next/edit-return, native owner/window changes, reader/source navigation and iPad/iPhone/RTL/accessibility acceptance remain NOT_RUN. No task is closed on source review or grammar alone.

## All-nine continuity

| IDEA | Preserved implementation / next acceptance boundary |
|---|---|
| 01 Sources | Original basket identity, retained excerpt and integrated Drop11; per-item consent/ACK retained |
| 02 Recognition | Handed original occurrence review; original recognizer/consent ownership retained |
| 03 Questions | This continuous original review flow; mounted original editor return remains open |
| 04 Formatter | Original producer ownership preserved |
| 05 Backlinks | Original canonical T5 supplier/index; no new global producer |
| 06 Study board | Captured filtered question review plus handed shared-document review |
| 07 Revisions | Handed historical preview; restore/naming owner retained |
| 08 Quick Capture | Original registration/service/producer ownership retained |
| 09 Comparison | Handed original two-pane differences and Find/Previous/Next retained |

Sidebar Tasks/Files/link navigation and original export work remain in the shared integration base; their distinct App/component acceptance gates are not upgraded by this change.

## Independent review correction before native qualification

Engine source review of initial `c2dc288abcaaad8c16e5f2f85e283ec046a96464` found that a late result of an explicit visible refresh could recreate a review already closed by the user. The follow-up binds Refresh to its originating visible review ID. Either that actual binding close or that actual onDismiss retires the matching refresh, so neither late success nor failure can reopen it. The intentional hidden refresh after the original editor dismisses has no originating visible review and survives old review callbacks.

The tenth focused method covers both close-callback orderings, both late outcomes and the legitimate hidden editor-refresh control. All original nine method bodies and helpers are byte-identical. No native attempt preceded this correction; the initial source and the review finding remain preserved. This is a production lifetime repair and additive regression coverage, not an assertion relaxation.

## Later native qualification

The exact ca4d source subsequently passed all ten focused methods on 2026-12-06 at 08:20:17 UTC. [Actual native10 result, complete custody and remaining App gates](pinkha-question-study-native10-20261206.md). The earlier NOT_RUN statements above record the state at source publication.
