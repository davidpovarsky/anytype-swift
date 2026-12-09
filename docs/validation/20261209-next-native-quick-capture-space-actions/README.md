# Original Quick Capture: space, open and appearance lifetime

## Delivered source

This delivery repairs ownership of the original coordinator's appearance, external opening, space selection and conflict-resolution tasks. It keeps every unfinished admitted task until actual completion, releases only its own current busy state, and lets internal open/move operations continue the admission that selected them.

- Fixed shared source: `9ecdbe947d40e85605324da075f86ab5913ed83c`.
- Source product commit: `461f471fed865d5f0cfb118b50151be64138d1e8`.
- Product tree: `de67c259511aeae36a1a8042026ce9af631e8b26`.
- Isolated branch: `codex/chatgpt-next-native-quickcapture-space-lifetime-e2a8983c-20261209`.
- Production file: `Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorViewModel.swift`.
- New fixture: `AnytypeTests/Services/QuickCaptureSpaceActionLifetimeTests.swift`.

The product commit changes exactly those two leaves. This documentation is added by a normal child commit. No force update or original producer replacement is involved.

**Qualification: source implementation and immutable source readback only. Swift parsing/typechecking, all 35 new cases, hosted App execution, mounted UI, device acceptance and native data behavior remain NOT_RUN.**

## The concrete problem and its boundary

In the preceding original source, initial appearance and space selection used unconditional busy-state defers. Their actual tasks were not all retained by the coordinator. Conflict resolution retained only one current handle. External `openDraft(spaceId:)` could replace the visible editor while one of those original RPCs remained pending; neither `setupDraft` nor `resetDraftState` released the old busy flag.

The immediately reachable source defect was a replacement editor that stayed locked until the old RPC returned. Once replacement correctly releases that old busy lease, a late unconditional defer can otherwise clear a newer action's busy flag. The latter overlap is an associated hazard closed by this change; it is not presented as an already-executed reproduction in the frozen source.

The original selection route also started a generation and then called an open/move method that started another generation. Adding general cancellation at every generation boundary without separating those entries would cancel the operation's own normal continuation. The implementation therefore distinguishes external admission from the internal continuation that uses it.

These are coordinator consumer changes. An operation token does not make the original service atomic, roll back a completed RPC, or provide a native conditional-delete receipt.

## Resulting original behavior

| Original entry or boundary | Resulting behavior |
| --- | --- |
| `onAppear() async` | Rejects cancelled, dismissed or published callers; synchronously admits one busy operation, retains its task and awaits that captured task. Original prewarm, editable-space ordering, remembered capture space and no-space handling remain. |
| `openDraft(spaceId:) async` | Keeps its original nonbusy API. It supersedes the old generation, retains its actual task and cancels only that captured task when its caller is cancelled. |
| `onSelectSpace(_:) -> Void` | Keeps synchronous admission, picker closure, same-space behavior and the original live action decision. It captures the source identity and retains the actual task across target inspection. |
| Internal open/move | Receives the admitted operation and generation. It does not start another generation or cancel itself. Move still invokes the original service with the exact captured source and destination identifiers. |
| Direct and reviewed conflict APIs | Preserve the original `SpaceView` async APIs, immutable review overloads, once-only admission, exact source witness, target-before-delete ordering and current positive deletion acknowledgement after late cancellation. |
| External generation retirement | Releases only the family's current generation-owned busy lease. It cancels all unfinished family tasks and keeps their handles until actual completion. |
| Task completion | Removes only that task's handle. Busy-state cleanup requires the same operation ID, recorded generation, current generation and busy ownership. It is independent of the old document identity because successful setup can replace the document in the same operation. |
| `onDismiss() async` | Preserves the original cleanup eligibility snapshot before retirement and awaits every retained family task, alongside the existing Clear, Send, subscription, discovery and cleanup tasks. |

No retirement was inserted into `setupDraft`, `resetDraftState` or the internal open/move continuation. The complete Send and Clear method bodies are unchanged. Their existing external generation entry now retires this same coordinator's old space-family work.

The discovery observer remains sheet-wide, with its original three-second interval and complete/partial result behavior. Subscription request identities still refresh at external generation admission and original setup. The View and its original `interactiveDismissDisabled(isProcessing)` rule are unchanged.

## Original contracts preserved

The original Service, Draft, Storage, document providers, editor, SpaceHub behavior, SDK, project, scheme and test plan are unchanged. Explicit Clear still acknowledges completed deletion after late cancellation; the current conflict consumer then leaves the deleted source for the already-obtained target. Dismissed or replaced consumers publish no stale editor state.

The conservative native move path still lacks a conditional source-deletion receipt and can report `sourceDeletionUnverified`. The new fixture uses that original failure and the original `targetHasContent` recovery path. It never manufactures successful native move authority, a created-object owner or a substitute producer.

The initial source receipt covered 46 complete fixed-ref bodies, 812,901 bytes. Product readback covered 47 complete bodies, 898,498 bytes, including the new fixture, with 45 protected bodies unchanged. Sixteen complete Git tree objects were hash-verified; their complete difference has exactly the two source leaves above.

## New fixture coverage

There are 35 distinct XCTest methods in the original canonical target path. The fixture uses original public coordinator callbacks, original protocol continuations, original `SpaceView`/`ObjectDetails`/`MockBaseDocument` models and scoped Factory registrations. Per-RPC cancellation witnesses observe cancellation independently of RPC completion. Existing hosted analytics/type setup is retained; no global singleton replacement is introduced.

| Cases | Coverage |
| --- | --- |
| 8 | Initial appearance admission, original remembered 1:1/recency behavior, no editable space, immediate replacement usability, late success/error and real newer Clear/Send busy operations. |
| 4 | Original nonbusy external opening, cancellation of an old caller without cancelling its successor, both completion orders during dismissal, and queued entries after dismissal/publication. |
| 6 | Empty and unedited source routes, exact move identifiers, conservative move failure, target-content recovery, actionable review after selection completion and live content re-evaluation. |
| 5 | Duplicate/same-space selection, replacement with late success/error, newer Clear/conflict busy overlap and actual selection drain. |
| 8 | Keep Both, target-before-discard ordering, positive ACK after late cancellation, stale lookup rejection, real newer Send/Clear overlap, both direct/reviewed conflict drain orders, retained-review once-only admission and original target-error behavior. |
| 4 | Mixed unfinished task drain, busy-versus-idle cleanup decision, sheet-wide discovery and original subscription identity boundaries. |

The 35 methods contain 295 XCTest assertion/unwrap calls. This is source inventory, not a claim that 295 runtime checks passed. Negative pending observations are bounded fixture scheduling observations while an original RPC is deliberately held; they are not production timeouts or service cancellation deadlines. Teardown releases fixture continuations and waits for actual callers before restoring Factory.

### Existing fixture accounting and target membership

All 12 existing Quick Capture fixture bodies remain byte-identical: 305 declarations, comprising 204 XCTest methods and 101 Swift Testing declarations. The six historical `AnyTypeTests/Services` bodies retain their exact original paths and contents. The six newer existing `AnytypeTests/Services` bodies also remain unchanged. The new fixture adds 35 XCTest methods for 340 total source declarations.

The new path uses canonical lower `AnytypeTests`. The original target `03C5C53F22DFD90C00DD91DE` includes synchronized root `3D0DC0E12DFC9BC000E555FD`, whose path is `AnytypeTests`. Its original exception set `3D0DC1052DFC9BC000E555FD` does not exclude the new fixture. The unchanged original scheme/test plan includes that target. This establishes source membership only; it does not prove successful native discovery or execution of any old or new case.

## Verification and remaining acceptance

`source-review.json` contains all ten complete production forward/inverse replacements, immutable source identities, protected-region accounting and all 35 fixture method names. Replaying the inverse restores the complete preceding VM exactly. `publication-readback.json` records immutable product parent/tree/ref, full-body hashes, the exact two-leaf delta and source membership.

Basic delimiter balance was checked as text; this is not a Swift parser or typecheck. Native execution was not allocated to this source worker, and no Mac build, test, cache or artifact was touched.

The source work does not establish mounted SwiftUI dismissal routing or outside-tap behavior. Cooperative dismissal may wait for an original RPC that has not returned. It does not force completion or guarantee native cancellation. Native move/storage correctness, App/iPad/iPhone behavior, SDK interoperability, offline recovery and release/TestFlight gates remain with the original owners and their separate acceptance work.
