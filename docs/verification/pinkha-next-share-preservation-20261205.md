# Original Share pipeline preservation

## Current correction after independent review

The published 80876/aee45 snapshot below retained two cross-process lifetime bugs: an App consumer's blanket cache clear could delete another process's unpublished staging; successful publication could delete files still held by the previous consumer. Those historic commits and their actual build evidence are preserved.

The successor uses one permanent AppGroup advisory lock inode for short synchronous operations on the original UserDefaults payload. It refreshes the original shared suite before comparing and publishing. No lock spans any NSItemProvider await. A producer captures the prior slot and refuses a stale completion if another producer publishes a different value. A consumer may acknowledge the previous slot during staging; the new complete publication remains possible after that acknowledgement.

Both original App send view models now pass the exact SharedContent value already saved by the original action service to clearSharedContent(content:). The acknowledgement compares that value against the current payload. It removes the preference only if the same value is still current, and removes only acknowledged owned folders that are not referenced by any newer payload. Publication never deletes a previous consumer's files. There is no blanket attachment-directory cleanup API. The old no-argument clear fails without mutation; an unversioned public save only creates an empty slot or accepts the identical payload.

An uncertain UserDefaults synchronize after publication preserves staged files because the payload may already reference them. Failed imports before publication still remove only their own staging. The original Codable shape, AppGroup identity, key, provider precedence, UIKit policy, routes, dependencies and native action service remain intact. This preserves the original single pending slot; it does not add a durable multi-share queue or claim background cache-eviction resilience. Replaced but unacknowledged files are deliberately retained.

Seventeen XCTest methods are authored in the complete original package. Five additional regressions use distinct actual managers/storage objects and the same suite/group: old acknowledgement during a pending provider after a file was staged, late old acknowledgement after new publication, competing producer completion, a metadata update that references the same file, and unsafe unversioned operations. The existing cleanup and lifetime assertions are strengthened to preserve staging and retain previous files until acknowledged. These successor tests are NOT_RUN, and compilation of the successor is pending at this source freeze. Original R1/R2 evidence below applies only to its exact historical inputs.

Exact two consumer path ownership checks: all 95 existing GCP worktrees clean; current Mac2 original file hashes match the base. Hooks are one acknowledgement argument each; original saveObjects and all other view-model behavior are unchanged. Provenance is recorded in cross-process-source-provenance.json. Full App/extension UI, separate-live-process behavior, simulator/runtime execution and physical-device gates remain open.

## Successor Apple build-for-testing

Source ca5c6a4983afdf51f7172c6353518c1c6369c6ab completed genuine Xcode build-for-testing R3 at 2026-12-05T22:05:06Z, exit 0, in 8.37 seconds. The full original package graph and 17-method XCTest bundle compiled and linked; all 75 input hashes remained unchanged. No simulator was booted. Both narrow original App hooks passed grammar parsing only. Raw log SHA256: 9b836f8784e52d75b8a1d405418f83bceca44346de91efa0ef152665a4b0b96d. The exact produced cohort is archived with a complete hash inventory; the earlier R1 failure and R2 cohort are retained separately.

The original -showdestinations query advertises an arm64 Mac Catalyst destination but also emits its generic empty-supported-platforms warning. That is eligibility only. A genuine original Catalyst execution is queued, with unchanged source, assertions and manifests, after actual host owners finish and resource admission succeeds. All 17 runtime tests, full extension/App and iPhone/iPad acceptance remain NOT_RUN.

## Historical first source handoff and native build evidence

Owner: PINKHA-NEXT-COMPLETION-PRO / engine-editor; conversation `conv-255b921ab603498188a57fe1ea49dfdb`; task `1221195927519406`.

## Why this changes the original implementation

The existing Share extension advertises up to 100 files, images, movies and URLs, but its controller reads only `inputItems.first`. The original importer loads providers concurrently while SharedFileStorage chooses a free name with a separate existence check; providers with equal filenames can race and the original `try?` silently drops a failed item. Before loading, the original manager removes the prior payload and every entry in app-group `Library/Caches`. An unrelated cache or a previously pending share can therefore be lost even when the new import fails.

The correction keeps the original actor, ordered TaskGroup, NSItemProvider, UIKit image policy, AppGroup, DI, Codable payload and application deep link. All extension items enter one operation. Text-first stable ordering remains. An unsupported or failed provider now fails the operation visibly through the extension context rather than publishing partial success. Publication of the same JSON payload occurs only after all inputs complete and cancellation is checked; prior payload/files remain on failure. The suggested conversation is included in that publication. The original DI reuses one actor per process, and reentrant import/clear calls explicitly refuse while a provider is pending.

File copies allocate a private UUID directory with atomic `mkdir`, preserve the original filename and bytes, and only then become referenced by the published payload. The original UIImage JPEG policy is unchanged and is not represented as byte-exact uploaded-image preservation. Cleanup is confined to the pipeline's `Library/Caches/SharedContent` directories. Legacy file URLs stay readable and are deliberately not deleted along with unrelated cache siblings. No schema, engine, SDK, entitlement, signing or production dependency change is introduced. The existing single-item import entry remains available and now throws failures; the only repository import caller is updated to the multi-item entry.

## Actual validation and limits

Twelve XCTest methods are authored in the original SharedContentManager package, using real NSItemProvider, Foundation filesystem, original actor/importer and UIKit. They cover 32 concurrent same-name copies, 16 real file providers, multiple extension items, Unicode text, previous-payload preservation, late failure, pending-provider cancellation, interleaved actor operations, safe cleanup and DI identity. They have **NOT_RUN** as of this source handoff.

The real Xcode 27.0 / 27A266a iOS Simulator build compiled and linked all 20 original dependency/package targets and the twelve-method test bundle without compiler errors. Inputs remained unchanged. Native R1 job `job_763f4e771a49` then failed before any test: the owned iPhone simulator could not spawn DTServiceHub (`Resource temporarily unavailable`). Exact original log and closed result are retained; final exit 73 at 2026-12-05T21:36:29Z. The first scheme command's argument error 64 is separately retained; the corrected original scheme/resolver query exited 0.

After the actual resource failure, only verified owned xcodebuild PID 3945 received SIGINT and only owned simulator `635AD6A3-A8AE-4A67-9043-881B3ABB1480` was shut down. The fallback used the already authorized strict-host-key GCP-to-Mac SSH route after new direct processes could not spawn. No foreign process, simulator or resource limit was changed. Source, compiled binary inventory, failed log and original xcresult remain available. A supported Xcode build-for-testing continuation may emit an original manifest for reuse; no manifest or native result is fabricated.

Full host Share UI, cross-process handoff races, physical devices, background cache eviction and the complete Pinkha App remain open. The same-process actor gate is not claimed as a cross-process lock. Existing fullApp/SDK/native producer ownership remains unchanged.

## Source and evidence

Base `84f5a81a35d5c22c3143a55ce1a5fdf01b816714`; the exact original before/after hashes and technical hooks are in `docs/validation/20261205-next-share-preservation/original-source-provenance.json`. Only eight product/test paths changed. Original manifests for AnytypeCore, Logger and AppTarget are unchanged; SharedContentManager adds its genuine XCTest target. Resolved original revisions are Pulse `c102aaa266ac69a26d08ee6861da710283988e3b`, swift-log `96a2f8a0fa41e9e09af4585e2724c4e825410b91`, SwiftProtobuf `c6fe6442e6a64250495669325044052e113e990c`.

Raw native evidence: `/Users/m1/builds/pinkha-next-255b921a/share-evidence/`. Private derived products: `/Users/m1/caches/managed/derived/92d52533dab4d13f0c8b617e/Build/Products`. Tests currently qualify compilation only, not runtime or product acceptance.

## Genuine Apple continuation

Xcode build-for-testing R2 completed successfully at 2026-12-05T21:40:56Z in 4.6 seconds using the same source and original cache after native R1 was terminal. All 72 source/lock inputs were unchanged; no simulator was booted by this build action. Apple emitted its original format-2 xctestrun for the one SharedContentManagerTests target and the 64-file cohort. This is a real test build, not execution of the twelve tests.

Manifest SHA256 `c41089b0c47545d37a13d806b83a38b6272aa957eca8abee6e8e430549dcf9c7`. The complete original cohort archive is 16,698,322 bytes, SHA256 `cfa731a6835a8cc0f5d7a5e48391db039d743a52e4e369fad0e59a10d3c7e74b`; all member hashes are retained. Mac2 inspection found the exact absolute MainThreadChecker runtime path in that manifest absent. No SDK alias, manifest edit or disabled checker was used. A genuine Mac2 Xcode-generated cohort is authorized, but its fresh host load admission at 21:46:20 UTC failed (load 629.27/356.46/215.23 and bounded process query timeout) before any Share job or device was started there. Source/evidence work continued while existing owners retained their jobs.

## Catalyst R4 actual failure and diagnosis

The unchanged original package executed all 17 tests on actual Mac Catalyst. R4 ended at 2026-12-05T22:36:13.171412+00:00 with exit65:11 passed,6 failed,8 failed assertions including2 unexpected errors;75 inputs were unchanged. Full original raw log, closed xcresult, source receipt and produced cohort are retained. Four failure cases compare /var and /private/var aliases of the same fixture directory; two delayed registered NSString provider flows report parseFailure. The successor canonicalizes the temporary root only at fixture creation, retaining every content/staging/ownership assertion. A separate original-package native observation records actual callback types/errors/bytes before any provider product fix. This operational probe is not product acceptance. No17-test PASS is claimed.
