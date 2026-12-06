# Pinkha: full review of one retained source excerpt

## Outcome and provenance

The existing source basket now offers **Read saved excerpt** for an item containing a retained excerpt. It shows the full saved text and recorded attribution after an authorized native metadata read. It requires neither a second collected source nor a provider fetch. It does not change retention permissions, stored metadata or the original editor.

Source: 97e61876343e37306bf31ee6ee59e0ec3cff66dc
Exact parent: 181718ef95be4217457f8857be32bacc5f0f9320
Branch: codex/chatgpt-wave15-next-retained-excerpt-20261206
Publication/readback: 2026-12-06 02:12:15 UTC, normal push, clean worktree.

Conversation: conv-255b921ab603498188a57fe1ea49dfdb
Real worker: agent-30674a23edc04dc3b3771c6d255c64dd
Heartbeat run: chat-b7578f4c020e43849da5337f9fd906ab
Project: Anytype / Pinkha; Asana1219604672449660; IDEA01 1219881052325191.

**Actual native result: seven XCTest methods passed, zero failures.** Five exact Swift files passed grammar. The three App files were not typechecked or mounted by the component run. This documentation-only child does not change the tested source. All times below are UTC; the raw XCTest log retains the Mac's printed local timestamps.

## The user flow

The accepted parent showed the saved excerpt as a three-line basket preview. The primary action opened the original reader, full comparison required two sources, and the capture form showed full text only during initial collection. A single already-collected excerpt therefore had no full read-only review from the reopened workspace.

The new context-menu and accessibility action opens the complete retained text, source title, provider, canonical reference, distinct section, recorded edition/license, retrieval/collection times and topic group. It has no text line limit, allows text selection, and follows recorded RTL/LTR direction. Missing metadata is reported without inventing an edition ID. The existing primary open, drag, quote, grouping, movement and removal actions are preserved.

The review uses the original PinkhaCollectedSource.capturedDocument projection, also used by comparison. Original text, sourceContext, version, license, raw provider payload and association remain unchanged. Link-only sources cannot manufacture excerpt text. Legacy retained excerpts remain readable when their original identity is insufficient for a new edition-bound read; their reader action remains unavailable with the existing explanation.

Opening a qualified source in the original reader is a separate explicit action. It rereads and validates the selected capture through the original owner, then passes the original source selection to the existing callback. No quote insertion, provider request or metadata write is added to the saved-text review itself. Actual offline SDK reading and reopening the App remain separate acceptance gates.

## Exact implementation boundary

Five files changed:

| File | Change |
| --- | --- |
| Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaCollectedSourceReview.swift | Immutable full-capture witness and per-presentation read lifetime. |
| Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaCollectedSourceReviewTests.swift | Seven focused original-model cases. |
| Anytype/Sources/Pinkha/Authoring/Research/PinkhaCollectedSourceReviewView.swift | Full retained text/attribution and existing-reader action. |
| Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift | Accepted reload generation and narrow original native read/validation. |
| Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift | Action, accessibility action and sheet. |

Input identity freezes capture UUID, accepted snapshot UUID, byte-exact Space/object IDs and a sorted-key encoding of the full original capture. Missing/duplicate capture IDs, recaptures, modified text/provenance/group/opaque association fields and Unicode-equivalent but byte-distinct values cannot reuse the witness.

The model validates the original nativeOwner, current capture and accepted generation; reads repository.sources() through readNative; validates the actual result; checks cancellation; and validates the current owner/snapshot again. There is no new owner, repository, query/index, provider or store.

The original reload() is the sole assignment site for sources. The source snapshot generation is retired synchronously when reload begins, and published only when its existing load generation is accepted. Body validation uses owner/scope/generation, without repeatedly JSON-encoding the basket or retained text. Full payload validation remains at input/read/action boundaries.

A new request clears earlier text. Completion matches the active request and input and is consumed once. Failure, cancellation, disappearance and an access notification from the actual Inspector repository retire protected text and reject late completion. The source header and metadata render only within the validated review.

## Original dismissal and reader route

Root independently reviewed Core/Input/lifetime, all seven cases and Model/View wiring. Its additional route check was completed against immutable97e source:

1. The review calls the model's original openSource callback after fresh validation.
2. researchModel() supplies controller.openSource(selection, related:false).
3. The controller enters its existing performAfterDismiss.
4. That method retires competing navigation, records dismissalHandoffGeneration, validates access and invokes the presenting editor's dismiss(animated:true).
5. Only the real UIKit completion, retaining the controller, rechecks navigation generation and authorization and executes the source action.
6. presentationDidDisappear preserves this matching dismissal handoff.
7. The original Presentation session runs openResolvedReferenceFromStandaloneSearch, presentInspector, existing exact-source preparation and publishInspector, then the original host's Inspector binding.

| Read-only original file | Git blob |
| --- | --- |
| PinkhaAuthoringCoordinator.swift | e115d3d4ef927747cb9bfcabff960a42ace1c57a |
| Modules/PinkhaTorahPresentation/.../TorahEditorSession.swift | 7e2ba35bda53443272f567f3e84cdb6e16b3c381 |
| TorahEditorHostModifier.swift | eb5bab72213b01a3357584256e3e514cbc2e7794 |

No local dismiss, delay or replacement router was added. The local onDisappear retires its own task/state after the original synchronous route handoff. Root accepted the source chain; **mounted nested dismissal and destination presentation remain NOT_RUN**. Full original route files and blobs are in the sealed packet.

## Ownership and retained preparation failures

Asana IDEA01, all nine ideas/children, Heartbeat and GitHub were read before allocation. Claim1221197135037587 was posted01:57:32. The same real worker/run identity was retained.

| Surface | Exact-scope evidence |
| --- | --- |
| Mac1 | 23 relevant worktrees,01:48:39; no dirt/errors; job_1ab9ce120ef3. |
| Mac2 | 32 relevant worktrees,01:48:41; no dirt/errors; job_020c46c42b03. |
| GCP canonical mirror | 30 extant worktrees,65 absent preserved registrations,01:55:38; no dirt/errors; job_6fbfe39e63ab. |

The GCP read used the existing authorized Sentinel root context after inspecting actual mixed file ownership. Earlier account-assumption failures were retained. No permission, owner, SSH trust or Git trust settings changed; no claim of95 live worktrees was made.

Isolated worktree: /Users/m1/builds/pinkha-next-research-255b921a/retained-excerpt.
It was created clean at181718 at02:02:37. No original SDK/editor/store/T5/history/QuickCapture producer was changed.

Preparation failures remain explicit:

- job_30a29ddabc68 refused an obsolete18.5 GiB budget before any Git/source action. Actual SDK leases were then confirmed closed, and a current live-lease/shared-App budget admitted source creation.
- job_8ff4f741f7d5 failed supplementary-Unicode JSON transport during a new test-file write. The partial Core file and empty owned temporary were inspected and recorded. Corrected ASCII-escaped JSON transport preserved exact UTF-8.
- job_768843696914 wrote all five final source files, but stripped the leading porcelain-status space in its accounting. The follow-up re-read all five byte-exact, parsed raw status correctly and ran grammar. Neither failed source controller ran tests or supplied a false product result.

No foreign file/process/cache or original fixture was removed.

## Native execution and exact tests

Job job_73c2216933e2 ran on Mac2 b9c3396a-d75c-4700-870e-9cb7387c97ae through SentinelX. Controller began02:13:59; actual Swift child11539 dispatched02:14:00 and ended02:16:46. Child/controller exit0.

Original full PinkhaKit package, clean TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea, Xcode27.0/Swift6.4/macOS SDK27.0. Build163.37s; seven XCTest methods0.016s, zero failures/zero unexpected failures. All250 package/App input files and417 tracked dependency files were unchanged before/after. Package/lock/mirrors/Git remained clean. No owned native process remained.

The three App files are included in the frozen manifest and grammar receipt; SwiftPM did not compile them as App files. Existing unrelated warnings remain in the raw log. No stub, dependency substitution or weakened assertion was used.

~~~text
/usr/bin/xcrun swift test
  --package-path /Users/m1/builds/pinkha-next-research-255b921a/retained-excerpt/Modules/PinkhaKit
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-revision-review
  --cache-path /Users/m1/caches/pinkha-next-255b921a-revision-review
  --disable-automatic-resolution --jobs 1
  --filter PinkhaCollectedSourceReviewTests
~~~

Only the owned compatible warm cache was reused, after sealing/verifying the prior12c full source/binary packet. The original mac-storage plan, exclusive workspace/cache locks and actual PID lease were used, with no simulator.

Actual admission:24,292,020,224 free bytes,50% free memory, UID headroom1085/global2242. The recorded disk forecast was the root's then-current6 GiB consumer growth +2 GiB OS +512 MiB own, total9,126,805,504 bytes. The finite child deadline was420s. Subsequent root plans do not rewrite this receipt, and old12/18.5/34.5 GiB forecasts are not permanent floors.

| Passing method | Evidence |
| --- | --- |
| testReopenedRetainedCapturePreservesExactTextEditionLicenseAndOriginalProvenance | Original Codable representation, capturedDocument, text/context/version/license/times/opaque metadata. |
| testScopeAndCaptureAreByteExactAndMissingDuplicateOrRecapturedSourcesAreRejected | Exact scope, capture UUID and generation; no duplicate/first-match admission. |
| testEveryChangedCaptureFieldAndUnicodeEquivalentPayloadRequiresANewReview | Full capture fields and byte-distinct Unicode invalidate the witness. |
| testLegacySavedTextRemainsReadableWithoutInventingAReaderEditionOrLinkOnlyText | Legacy visibility, no replacement edition, no invented text or retention permission. |
| testOnlyLatestMatchingRequestCompletesOnceAndNewSnapshotCannotAcceptOldReview | Current matching request only; completion once. |
| testFailureCancellationAndAccessRetirementClearTextAndRejectLateSuccess | Failure/retirement clears text and rejects late replies. |
| testLongHebrewCaptureRetainsEveryByteWithoutTruncatingOrNormalizing | Synthetic4096-line Hebrew/niqqud/emoji/newline capture preserves UTF-8, UTF-16 count and ending. |

The long-text case took0.008s including fixture/encoding work. This proves bytes, **not mounted SwiftUI rendering speed or SDK reopening**. No real private-text upload or new external API request occurred.

Grammar:5/5 exits0, empty diagnostics, unchanged source; receipt f621b4bf76d42f6975a9982e26abff74780f75e94aa491c57401a946b9479d23.

## Complete sealed packet

Verified02:21:14 by job_5f9da6c65887:

/Users/m1/builds/pinkha-next-research-255b921a/retained-excerpt-native/retained-excerpt-97e6187-evidence.tar.gz

| Evidence | Exact value |
| --- | --- |
| Packet size | 9000829 bytes |
| Packet SHA256 | 55c6b24949080d7b704b3a2304a933718f39506267627ae4852a239f714eef29 |
| Members | 759 regular; 758 indexed plus lowercase manifest.json; zero links |
| Manifest SHA256 | 386c6e07e363b80421c7a239c4b3ef19aef37a217228cc8eae90f131ada42bbd |
| Native receipt SHA256 | 66fed9ef16750898673fbfb50be3229fe62df52efd71eab1f7001812e967fcc5 |
| Native log SHA256 | ea6d0757a60366a35f51f78b5f88ab16c41ce1ccf229e20a0fe0913fb2baad9d |
| Runner SHA256 | b42e49c627840daebe520705fe5cf6795097823c7a6dfa28a6119710a9e9376c |
| Actual executable | 27,171,120 bytes; 88cf1a00fc57cc692291ccb930b132edd92aec19d9573f1ef6da1d24de3cf29e |
| Full XCTest bundle |38 regular members; manifest9b952c3eefc9ca91292eb5f1d65c95a3c344eb257493f01711f07535005d2201 |

All759 members were read back. The manifest's files object maps each of758 indexed paths to size/hash/mode. The packet includes full250 inputs,417 exact dependency files, real38-member binary, logs/runner/grammar, original route sources, ownership, all nine IDEA snapshots and preserved preparation failures. The actual bundle is separately retained under retained-excerpt-native/r1/PinkhaKitTests.xctest before cache reuse.

Root owns copying/encrypted archive PUT/GET. This report makes no new encrypted-upload claim before its actual receipt.

## Nine-idea acceptance map

All nine tasks were reread during this work and remain OPEN.

| Idea | Existing/current implementation | Remaining acceptance or original owner boundary |
| --- | --- | --- |
|01 Basket | Original collection/identity/performance/ordering/retention plus this full single-excerpt review. | App reopen/offline/windows/drag/quote/accessibility; original storage/quote writer. |
|02 Recognition | Original explicit consent/service plus handed occurrence/context/dismissal review45ab. | Original editor selection→confirmation→link/Undo/reopen/accessibility; no automatic private upload. |
|03 Questions | Original edit/resolve, review/removal1243, question→sourceb46 and source→question12c. | Real datastore, anchors after structure/Undo, permissions, multi-client. |
|04 Reference format | Original provider/formatter labels and export consumers. | Global/document-style owner, original export gates; no canonical rewrite/new formatter. |
|05 Backlinks | Existing T5/ref supplier plus actual-field list/sort/filter consumer. | Original service completeness, link/unlink/freshness/permissions and mounted navigation. |
|06 Board | Original adaptive board, current-question canonical topics and local source↔question workflows. | Original admitted topic→other-document T5 contract remains missing; no inferred topic/source mapping. |
|07 Revisions | Original saved-revision producer and prior historical-block review9a9. | Durable checkpoint/restore/Undo/native ownership; new original naming-draft task1221200402528606 stays protected. |
|08 Quick Capture | Original capture/drafts plus current original-owner/root lifetime/ack work. | Their SDK/App/Share/publication/triage acceptance; no duplicated producer. |
|09 Comparison | Original panes/edition/insertion/scroll routes and earlier text differences. | Mounted adaptive RTL/rotation/selection/provider/insertion evidence. |

The original2048-source610ms→9.7ms basket evidence is preserved and is not attributed to this change.

Next approved investigation: measure actual production source→question body validation at2048 questions, then remove only redundant JSON encoding under its accepted generation, keeping full payload checks around fresh reads/actions. This needs a fresh ownership audit and isolated source; no performance gain is claimed here.

## Gates left open

NOT_RUN here: full original App typecheck/mounted UI; actual SDK datastore or cold reopen; provider runtime; iPad/iPhone, VoiceOver/Dynamic Type/keyboard; mounted text copy/performance; nested presentation; offline recovery/account/window transitions; multi-client/CAS; T5 global/topic completeness; history/QuickCapture producers; export parity; TestFlight/release.

No IDEA/parent task is closed from these component results. No held producer or original dependency was replaced.
