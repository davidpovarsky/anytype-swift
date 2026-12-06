# Original document attachments: open the native preview from Files

## Source and result

The original document sidebar now offers a separate Preview action for a committed native file attachment. The existing row still reveals the same block in the original editor. Preview uses the actual target object, current original file metadata, the existing native preview provider and EditorRouter.

- Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`.
- Worker: `agent-30674a23edc04dc3b3771c6d255c64dd`; Heartbeat run `chat-b7578f4c020e43849da5337f9fd906ab`.
- Accepted base: `b38831d633be8c37fd8a3b8dc2a426bf1f58c0eb`.
- Frozen implementation: `7a7d39d0475a3fe2c64c22375ae0db6b8710cf0e`.
- Branch: `codex/chatgpt-wave15-next-attachment-preview-20261206`.
- Fresh original upstream develop: `7f4faf14b1d14274564a182c223d408527ce028f`.
- Six implementation/test files, 414 additions and 26 deletions. Diff SHA256: `836aca25947e9dd3b1a9d57f1323ad771aace0f52270cfad231dad2013ea3c09`.
- Source publication and normal remote readback: 2026-12-06 04:39:46 UTC.

This is a source-only App feature handoff. Six actual grammar parses passed. The nine genuine App test methods have not executed. There is no new App or component native binary, mounted UI result, successful download, offline result or device acceptance in this packet.

## User action and original mechanism

Files rows retain the existing reveal action, keyboard movement, rotor entries, block identity and saved scroll anchors. A separate 44-point Preview button is available only for a committed native file with a nonempty actual target object. Images, files, audio and video continue through the original file metadata and preview handler mapping.

The captured selection contains the original block ID, target object ID, target Space ID and original file content type. The resolver checks those identities as UTF-8 bytes, current block content and readiness, current native target details and deletion state. An archived target remains eligible under the original file route. Current filename and other display metadata may refresh for the same exact target. A missing, replaced, retargeted, deleted or unready item is rejected instead of being resolved from its visible label.

The existing `PreviewRemoteItem` initializer may begin an original download. Consequently projection, capture, resolution and view rendering never instantiate it. A request creates it once only after actual dismissal and final original context validation, then dispatches `MediaFileScreenData` through `EditorRouter.showEditorScreen(data: .preview(...))`.

The request captures the original `PinkhaNativeBlockNavigation.Context`, verifies actual document identity and uses the existing native traversal and full path validation. Action-time checks retain actual account, Space, document, native owner, window, editor and original presentation lifetime. The request is consumed before preview construction to prevent duplicate download/presentation dispatch from the same request.

The NativeHost uses its actual overlay dismissal callback. All eleven competing retirement sites clear the pending attachment request together with the existing pending linked-document route. Inspector opening, another navigation request and detach retain their existing cancellation and presentation behavior. The Coordinator uses its existing `performAfterDismiss` completion transaction without changing that transaction.

The original Context, EditorRouter, FileDetails, PreviewRemoteItem, provider handlers, native editor, SDK and file storage are unchanged. The original Router's prepared-managed boundary remains explicit: this route is admitted only for the original BaseDocument. The original Router still schedules its own MainActor task; successful dispatch does not establish that the destination was actually presented.

## Exact downstream scope

| File | Change | Frozen Git blob |
| --- | --- | --- |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeAttachmentPreview.swift` | New immutable selection and once-only, context-bound native route request | `1613e0441007ad1b435f72111fcac9ff4f6818a3` |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeSidebarItems.swift` | Preserve actual target ID and byte-exact attachment projection equality | `72b23e54c54f1f7498af1b2ef8d64bd5694dc456` |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift` | Separate Preview action and current-item request capture | `23274a9a8a56e10fe623640ef7066849de075cef` |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringNativeHost.swift` | Original dismissal completion and pending-request retirement | `793f514f620ab989472796ebed739968a871676d` |
| `Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift` | Existing presentation transaction and Sidebar callback | `3586121c511d4e6b772190dcb901cf555d89a69e` |
| `AnyTypeTests/Pinkha/PinkhaNativeAttachmentPreviewTests.swift` | Nine genuine original Services fixtures, runtime NOT_RUN | `4428124d35773e0cf470882373b0edffa8e50e5d` |

All six published files were independently read back through GitHub. The four changed preimages match the accepted base exactly. Twenty-one source contracts, including the original preview callsites, provider constructors, Context, Router, project and test plan, are preserved in the packet and compared to their original Git objects.

## Ownership and source custody

The exact-path audit completed at 04:25:59–04:26:06 UTC: 40 Mac1 worktrees, 37 Mac2 worktrees and 30 present GCP worktrees, with no scoped dirty, staged or untracked conflicts and no audit errors. Sixty-five absent GCP registrations remain unknown; their absence is not a release of ownership.

The current Pinkha Heartbeat records and a bounded cross-project owner projection were read. The original image capture, Sidebar, native document routing and presentation handoffs were reconciled explicitly. The root authorized this downstream consumer scope; the engine worker confirmed that its original FileActionsService, item provider and server-configuration audit is disjoint.

The Asana claim is `1221197894496144` on Sidebar task `1220172423938123`. All nine study ideas and the complete project were read again: 151 tasks, 99 open at that snapshot. Original SDK, T5, formatter, Quick Capture registration, history restore and native editor producers retain their ownership.

The isolated Mac1 worktree was created from the current root base after the Tasks and original download intakes. Its materialized source measured 2,297,173 bytes against a 64 MiB source-only forecast. No compiler, simulator or dependency cache was allocated for this feature.

## Validation and limits

| Gate | Actual result |
| --- | --- |
| Six changed/new Swift files, original Mac1 `swiftc -frontend -parse` | PASS, 2026-12-06 04:37:45 UTC; empty diagnostics |
| Original synchronized test group, test plan and physical test-file identity | Verified configuration and membership |
| Nine new App XCTest methods | NOT_RUN |
| Full App typecheck and original SDK consumer integration | NOT_RUN |
| Actual UIKit dismissal, account/window changes, Inspector coexistence and provider/router execution | NOT_RUN |
| Original download/offline cache, iPhone, iPad, RTL, keyboard and VoiceOver behavior | NOT_RUN |
| Source review of selection and nine fixtures | Independent engine review CLEAR against the actual original Services declarations |
| Full original UI/product/release acceptance | Open with its original owner |

The nine source fixtures are:

- `testOriginalFileTypesKeepTheirActualTargetAndMetadata`
- `testOnlyCommittedTargetsOfferPreviewWithoutLookingUpUnreadyFiles`
- `testRemovedRetargetedReplacedAndUnreadyBlocksRejectTheCapture`
- `testFreshOriginalMetadataIsUsedAfterDismissalWithoutRetargeting`
- `testCanonicalEquivalentIdentityCannotChangeTheSelectedBlockFileOrSpace`
- `testMissingMetadataNeverInventsAFileOrSpace`
- `testArchivedFilesRemainEligibleButDeletedTargetsAreRejected`
- `testRepeatedFileTargetKeepsEachOriginalBlockIdentity`
- `testNativeByteChangesRefreshTheAttachmentProjection`

These fixtures use the real original BlockFile, BlockInformation, ObjectDetails and FileDetails definitions. They cover current original file types, committed targets, removed/replaced/retargeted/unready blocks, refreshed metadata, exact Unicode identities, absent metadata, archived/deleted state, repeated targets across different blocks and projection invalidation. They intentionally do not create a preview/download. Their presence and grammar are not an execution claim.

The original test target is `03C5C53F22DFD90C00DD91DE`, synchronized group `3D0DC0E12DFC9BC000E555FD`. The new file is not in the group's membership exceptions; the original plan includes the target without selected/skipped methods. The case-insensitive host's configured `AnytypeTests` path and Git's `AnyTypeTests` path refer to the same physical file. This is configured membership, not compiled XCTest discovery.

## Closed source-only evidence packet

- Mac1 path: `/Users/m1/builds/pinkha-next-255b921a/attachment-preview-evidence/attachment-preview-7a7d39d-evidence.tar.gz`.
- Size: **473,146 bytes**.
- SHA256: `890155f84c5558101472bdf44e64704bb8e3a476320cfd36ca68b73b0b5c35a1`.
- 52 regular members: 51 indexed files plus lowercase `manifest.json`; zero links.
- Manifest SHA256: `4ae9d9f978ebb714b38f2dd9285866e6d96d95e4aa98e04de1675a5e87b11cd4`.
- Every member was reopened and its size, SHA256 and mode checked at 2026-12-06T04:46:26.059576+00:00.
- Contains six exact product/test files, twenty-one original contracts, four preimages, source diff, actual grammar and target-membership receipts, ownership, original source preparation and publication evidence.
- No native binary or native test result is included or implied.

The root performs independent intake and encrypted archival. This handoff does not claim an archive PUT/GET before a separate actual receipt.

## All nine ideas remain in view

| Idea | Current bounded progress / protected continuation |
| --- | --- |
| 01 Source basket | Original identity and load-cost handoff retained; complete retained-excerpt review integrated; original grouping and retention ownership preserved |
| 02 Reference recognition | Occurrence review and original confirmation flow implemented; original consent/provider and mounted acceptance remain |
| 03 Questions | Full review/removal, linked sources, source-to-questions and accepted-generation presentation checks implemented; original canonical storage and full App acceptance remain |
| 04 Formatting | Original formatter/provider ownership retained; no parallel formatter |
| 05 Backlinks | Original canonical related-document and Properties routes retained; no new global query or T5 index |
| 06 Study board | Original adaptive board, topic relations and current-document question workflows retained; global query claims remain limited to actual provider support |
| 07 Revisions | Historical block preview handed off; original restore/checkpoint/naming producer remains owned |
| 08 Quick Capture | Engine/root original service, draft and cleanup work retained; original published-object registration remains owned |
| 09 Comparison | Original two-column reader, exact-byte differences and captured excerpt insertion retained; actual mounted acceptance remains open |

The workspace now also contains the accepted original task complete/reopen action and this source-only Files preview action. Broad Sidebar, Stage 3 and IDEA tasks stay open. Further work must start from the latest qualified root and a fresh exact-path ownership audit; it must preserve the original UI and provider owners.

## Rollback

This isolated leaf changes only the six downstream paths listed above. Reverting the implementation commit removes the additional Preview action and restores their exact accepted preimages; the original file provider, editor, router, storage and user documents are unaffected. Root integration and release decisions remain with their existing owner.
