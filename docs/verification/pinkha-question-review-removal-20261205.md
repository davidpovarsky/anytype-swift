# Question review and explicitly confirmed removal

## Qualified source and ownership

Implementation: `1243d3b9cbfc385e4edb4f8fdca3ae276af93079`  
Base: `4aac998ee478527c61bd6b07e87a44c6920d3ee7`  
Branch: `codex/chatgpt-wave15-next-question-review-20261205`  
Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`  
Real agent: `agent-30674a23edc04dc3b3771c6d255c64dd`  
Heartbeat run: `chat-b7578f4c020e43849da5337f9fd906ab`

This is the isolated IDEA03/06 consumer implementation allocated in Asana comment `1221196207513839` on task `1219878944126260`. The original source was committed and normally pushed at 2026-12-05 23:25:31 UTC. GitHub and the exact remote branch were independently read back. Root independently reviewed all six files and all ten new tests and reported CLEAR before qualification.

The ownership preflight covered Asana parent/child handoffs, current Heartbeats, GitHub, and scoped server worktrees. Original Quick Capture, T5, history/SDK and editor producer ownership remains in force. The exact six paths were clean in 28 relevant Mac2 roots, 13 relevant Mac1 roots and all 30 existing non-bare worktrees in the canonical GCP Git inventory. The latter inventory listed 96 registrations: one bare mirror, 30 existing non-bare paths and 65 absent/prunable paths. Registrations were not reported as 95 currently existing worktrees, and none were pruned. An earlier broad GCP traversal had truncated output and was not used as a clean-scope proof.

## Product behavior

The existing workspace already created, edited, resolved and reopened questions. Its resolution preview was limited to three lines, while the editing action was unavailable to read-only users. The production repository already had `removeQuestion(expected:)`, but the workspace exposed no removal action.

The original question row now offers “View question and resolution”, including an explicit VoiceOver action. The sheet presents the complete, selectable question and resolution with kind and status. Read-only users can read the complete content. Existing row navigation, edit and resolve/reopen actions remain intact.

Removal requires an explicit destructive confirmation. A transient request freezes the exact question, Space, object, anchor, text, resolution, state and timestamps. Immediately before invoking the original removal method, the model reads the current questions and requires exactly one matching identity and the same encoded source bytes. Missing, duplicate, changed or differently scoped values are rejected. Canonically equivalent but byte-distinct Unicode is not silently substituted.

The new model method uses the existing `save` path and `nativeOwner.performMutation`. It checks current permission and the original owner lifetime and calls the unchanged production `repository.removeQuestion(expected:)`. No direct SDK/RPC, replacement owner, new store, new association model or alternate editor was introduced. No live user question was removed during development.

Confirmation changes state synchronously before creating an asynchronous task. An unconfirmed or cancelled request cannot dispatch. The in-flight action runs once, and dismissal is disabled while it awaits acknowledgement. A thrown or uncertain result remains visible; it is not treated as a successful removal and is not automatically retried. A successful acknowledgement is still authoritative if task cancellation follows it. Retiring the presentation rejects a late result from that presentation.

## Six-file scope

| File | Change | SHA-256 |
| --- | --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchQuestionRemoval.swift` | New transient confirmation/request state | `0413e1b91becedc60ecbbc770027f41bae0e3d1cd4e017862c76023875e11826` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionRemovalTests.swift` | Seven new state methods | `c0bf7baa0428a84a6b937b85def967304087f79a6920d3685468bbdd4c31ff73` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchRepositoryTests.swift` | Three new production-repository methods using its existing fixtures | `71abee660862977b853625e80d3b6dac6f60bcdf3ccad66566c055abe458f795` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionReviewView.swift` | New original-workspace review sheet | `ba519c0fc9414a37661102224ef892ccd4d813df33f6cbb9deda23a6137f0a2a` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | Narrow original save/removal bridge | `8062a6c7bb3d02e2ae3dabeabcf281888002a682c4aea28d71ce9ccf9218f363` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | Narrow review-sheet entry | `16bcd3f7960a78c146f752dc0dcb100c38ef47d52856bb5167286f8da8861a5a` |

The exact inverse of the three edits to existing files reproduced their original bytes. Production Repository, metadata store, native owner, original controller and SDK source did not change. The original `Sources` file-system-synchronized Xcode group includes the new App file; no project membership edit was required. The project file used for this source check has Git blob `88772019f5aa881432cc6b1bea1fc4bb2a63c108`. Membership inspection is not an App typecheck.

## Native qualification

Mac2 Sentinel job `job_cbefb97d277c` succeeded from **2026-12-05 23:53:22.139316 to 23:54:49.414841 UTC**. The Swift test process was dispatched at 23:53:23.846530 and ended at 23:54:48.502259 UTC. The XCTest log uses the host's display timezone; these UTC times come from the runner/controller receipts.

Toolchain: original full PinkhaKit package, Xcode 27.0 (27A266a), Apple Swift 6.4 (`swiftlang-6.4.0.34.1`), macOS SDK 27.0, arm64. Original clean TorahInspectorKit dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` was used without a substitute.

Exactly **10 new XCTest methods passed, zero failures**. The seven transient-state cases are:

- `testConfirmedRequestRequiresSameExactQuestionAndScope`
- `testRequestRefusesMissingAmbiguousAndUnicodeEquivalentSnapshots`
- `testConfirmationCancellationDoesNotDispatchOrAuthorizeAnotherRequest`
- `testCancellationBeforeDispatchAndRetiredConfirmationDoNotWrite`
- `testOnlyAcknowledgementSucceedsAndDuplicateConfirmationDoesNotWrite`
- `testFailedOrUncertainWriteStaysVisibleWithoutBlindRetry`
- `testRetiredPresentationCannotAcceptLateAcknowledgement`

The three repository cases are:

- `testConfirmedQuestionRemovalPreservesOtherQuestionsBlockAndCanonicalLinks`
- `testConfirmedQuestionRemovalRefusesNewerSnapshotAndUncertainRetry`
- `testConfirmedQuestionRemovalPreservesReadonlyUnknownAndCancelledMetadata`

These three methods execute the production Repository against its **existing component metadata test fixture**. They are not executions against a real SDK/device datastore or the App's native write owner. Controlled completions in the seven state methods establish timing behavior, not native persistence.

Command:

```text
/usr/bin/xcrun swift test
  --package-path /Users/m1/builds/pinkha-next-research-255b921a/question-review/Modules/PinkhaKit
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-revision-review
  --cache-path /Users/m1/caches/pinkha-next-255b921a-revision-review
  --disable-automatic-resolution --jobs 1
  --filter "(PinkhaResearchQuestionRemovalTests|PinkhaResearchRepositoryTests.testConfirmedQuestionRemoval)"
```

All **234 source inputs and 417 tracked original dependency files** had identical before/after manifests. Package, resolution and configuration bytes were unchanged; both checked mirror files remained absent. The source and dependency worktrees remained clean. The previous revision-test source and complete binary had already been sealed in packet `36d4831e628fa3a216f060b6cf9df3bf510a7dc92cff25c6ef540b90162743fc` before this compatible owned cache was reused.

Fresh resource admission retained the original 200-process headroom, 34.5 GiB disk and 3.5 GiB memory-fraction gates. Actual admission recorded 1,154 per-UID slots, 2,321 global slots, 44,047,167,488 bytes free disk and 39% `memory_pressure` free percentage. The percentage is a capacity proxy, not an exact free-RSS measurement. Other owners' SDK and test processes were observed and left untouched. No simulator was used. Postflight process queries succeeded and found no remaining native process for this source/cache.

The exact three App files each passed `xcrun swiftc -frontend -parse` with exit 0. These are **syntax checks only**, not compilation/typechecking of the App or mounted UI tests.

### Preserved first attempt

R1 `job_1b707329ce50`, 23:44:52.813572–23:47:22.606361 UTC, failed when the resource-preflight `ps -axo uid=,pid=,comm=` exceeded its 15-second timeout during a shared host stall. It dispatched **no Swift test or grammar process**. Its runner, original controller traceback and before manifests are retained. This is neither a test failure nor a passing run.

R2 used bounded numeric process-count queries and a recorded progress file. The frozen source, selected ten methods, dependency, capacity gates and owned cache were unchanged.

## Evidence custody

Complete packet on Mac2:

```text
/Users/m1/builds/pinkha-next-research-255b921a/question-review-native/question-review-1243d3b-evidence.tar.gz
```

Sealed at 2026-12-05 23:57:11.019229 UTC by job `job_a5885611eab0`. The archive was reopened and **all 709 regular members** were checked individually. It includes all 234 measured source inputs, 417 original dependency files, the complete actual XCTest bundle, R1/R2 runners/logs/receipts/manifests and source membership context.

| Artifact | Bytes / SHA-256 |
| --- | --- |
| Complete packet | 8,088,541 B; `1fe6de53e112495426c046520dfb4575fc18950080c8f9ab39174476ba289d32` |
| Packet manifest | `87619acbc40b0cefa2c3976587156dce0db013b14288a5375e80a82321333ad8` |
| Actual `PinkhaKitTests` executable | 24,483,456 B; `c3cfbe950d272a35e0418eed620ae301259e12abc15b25cb7c773f29f1327379` |
| R2 test log | `d3fd139593f73cc610c4be607080517895492b8569a97c0fbeb663b080c83928` |
| R2 runner | `a10691179ebb73881900a33d59bed0da4f0b26683e36601e4ba14cd7c7335406` |
| R2 receipt | `2baca36983c659d909ca53c2ce1510b648f2c2008086c3b2949c981a845c7be3` |
| Source manifest | `906ce73d8456634789fdff10365da85bdb930935b1e3b109831bf8ec56793b1d` |
| Original dependency manifest | `951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46` |

Encrypted archive intake belongs to the root agent. This leaf does not claim a new encrypted PUT/GET.

## Remaining product acceptance

The source and ten component cases are qualified within the limits above. The following remain NOT_RUN for this feature: original App typecheck/mount, full question and resolution selection in the installed sheet, RTL/Dynamic Type/VoiceOver/keyboard interaction, action-time native permission/owner changes, real persistence acknowledgement and cold reopen, multi-client conflicts, actual iPad/iPhone behavior and release gates.

The existing authoring UI selectors remain unchanged. They have not been extended or executed as a substitute for the genuine App/SDK gate. IDEA03, IDEA06 and the nine-idea parent remain open; this handoff does not imply their complete product acceptance.
