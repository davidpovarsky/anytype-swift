# Revision bookmark metadata remains readable after successful writes

## Result and exact scope

The original bookmark store could save valid names while producing more bytes than its own reader accepts. This change checks the existing 262,144-byte limit before metadata compare-and-set. Overflow now throws the existing `unsupportedMetadata` error without writing, so previous revision names remain readable.

The correction is inside the existing `PinkhaRevisionBookmarkStore`. Its original envelope, JSON sorted-key serialization, metadata key, public API, row/name limits, conflict handling and metadata adapter remain intact. Save delegates to merge as before. Merge/save and remove use one private encoding function; decode and encode share the same private byte limit.

- Base: `a527ee87b46383c8d291823226f38aa37534ef93`, tree `0271089ef50514a44cf23550c8533a8386b4f2ba`.
- Branch: `codex/pinkha-completion-bookmark-budget-20261204`.
- Scoped task: [1221156688270879](https://app.asana.com/1/1219597879016953/project/1219604672449660/task/1221156688270879).
- Original feature/acceptance task: [IDEA07](https://app.asana.com/1/1219597879016953/task/1219878944126484), still open.
- Product: `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionBookmarks.swift`.
- Tests: `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaRevisionBookmarksTests.swift`.

## Original-source failure

The existing save contract accepts 120 Swift Characters per name and at most 256 bookmarks. A valid multiscalar name can occupy many UTF-8 bytes. The new fixture uses 120 family-emoji Characters per name and fewer than 256 rows; the initial metadata is accepted by the original reader.

On the unmodified original product, the new save regression performed one metadata CAS and returned success with **262,272 bytes**, exceeding the existing reader budget. A freshly created store then threw `unsupportedMetadata` while opening that saved metadata. This was one executed method with five failures, including the final reopen failure.

| Native invocation | Actual swift-test result | Executed scope |
| --- | --- | --- |
| Original product, job `52b8fd37933e`, 05:47:17–05:48:13 UTC | Exit 1; one method, five failures | Save overflow and fresh reopen |
| Fixed product, job `5f9f713e2bac`, 05:51:39–05:51:47 UTC | Exit 0; three methods, zero failures | Save refusal, merge refusal, normal persistence |

Sentinel's outer red wrapper exited 0 because it successfully captured the failed native process. The red result is explicitly a test failure; it is not reported as PASS.

## New focused coverage

1. `testSaveRejectsUnreadableMetadataBudgetWithoutMutation`: readable initial metadata, valid bounded name, refusal before CAS, zero writes, exact prior UTF-8 bytes retained, fresh store opens the same rows.
2. `testMergeRejectsUnreadableMetadataBudgetWithoutMutation`: the same no-write and exact-preservation contract at the native-restoration merge boundary.
3. `testUnderMetadataBudgetPreservesMultiscalarNamesAcrossReopenAndRemove`: normal save performs one write, fresh reopen preserves IDs and exact multiscalar name, removal performs the second write and restores the exact original metadata bytes.

The existing seven methods are byte-identical to the base after removing only the new addition. Their earlier FINAL04 R2 evidence was reused; those methods were not selected again.

## Native source and dependency custody

The **full original PinkhaKit package** was compiled with its original manifest, resources, target memberships and lock. The fixture uses the existing `RevisionMetadataFixture`; there is no replacement engine or stand-in package. The exact original production metadata adapter was read for scope: it supplies owner/ACL/CAS/readback protection but does not enforce this serialized byte budget.

Mac2 host `b9c3396a-d75c-4700-870e-9cb7387c97ae`, macOS 27.0 arm64; Xcode 27.0 and Swift 6.4 via `/Applications/Xcode.app/Contents/Developer`. Private source/cache path: `/Users/m1/builds/pinkha-completion-engine-f3d749a0`; new package scratch `spm-build-bookmark`. No other agent's source or build cache was altered.

Both runs checked all 163 original-package source/resource files before and after, with unchanged `Package.resolved`. The exact locked TorahInspectorKit dependency is `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, tree `b077537bdf3514e1c3a89165688e0b9006715d95`, clean. The green run additionally verified all 417 tracked dependency files unchanged.

The changed product was written with a current modification time. The raw green log shows the actual changed source compile at lines 79, 81 and 83. The test binary changed from UUID `488E3A7E-B2FB-318D-A9A2-9746A3512C59` to `F59C4479-91BD-3117-8D3B-D60000C629D3`. Exact binary hashes are in the native receipts.

One post-test qualification script initially required a trailing space after the compiler marker and failed. Its failure is retained in `postflight-attempt1.json`. Inspection found the actual marker without that space; the corrected parser recorded the existing compile lines and binary receipts. No source, test or native run was repeated for that bookkeeping correction.

## Evidence and hashes

| Artifact | SHA-256 |
| --- | --- |
| Original product | `1a6c028324e18f9b63288f75a6ae8b4bfe4b518176a374ac19e49780e9be57d6` |
| Fixed product | `59cc311c2ee214cc2f50594848a67f91dc344b8d5977ba7b8df945d2a8ea98cb` |
| Test file | `94b9ae77a7cf3b11b51a8add08514d116e834f8aa6ff7c20c9055c388ee80f92` |
| Red raw log | `7be9fcd8b144040c0c2be46629db39fc83260e19cfbfe6323064361e279905cf` |
| Green raw log | `e15e7995a080aaeeaf2704b56e72c85a6ffe6e285ee2927a73cba66045cd6fe0` |
| Native evidence archive, 49,580 bytes | `3fcf7f173425a72b6a513da7fe6525f858c3fc406518d48acb9d180be773ebee` |

The archive is retained at `/mnt/development/projects/evidence/pinkha-completion-bookmark-budget-20261204/native-evidence.tar.gz`; its 18 literal files are published here. Raw logs retain their original bytes, including compiler formatting. Source and evidence indexes, commands, native preflight and results are included.

## Ownership, provenance and remaining gates

Fresh exact Asana, Heartbeat, peer Git/path presence, remote branch and process checks preceded reservation. The actual FINAL02 Mac checkout and FINAL04 core checkout contained both clean original targets. Other older peer checkouts lacked the paths, which was recorded as absence rather than clean qualification. Details are in `ownership-receipts.json`.

The existing downstream feature originated in `a58b98ce83a4d4579668dcf4b446745e465f91dd`; its current product blob was `9c7ad5d2a50fd032c282566463130475d8292c1a`. The current provenance map blob `ebe107e7407655efc26f3cbd4a31d4b60bd5f1bb` has no bookmark entry and remains unchanged. Parent owns any required map integration.

The scoped result proves the original store's component behavior with the original protocol fixture. It does not accept actual History RPC lifetime, original native checkpoint production, live writer/ACL persistence, cross-client atomicity, restore/Undo, complete App/UI or TestFlight. Original producer, SDK, Journal, writer and UI owners continue their existing work.

The `codex/` publication branch avoids the unchanged broad `pinkha/*` push trigger. All existing workflow branch/path filters are checked against the exact staged files before publication; no workflow is changed. Eventual full-candidate CI and App release gates remain required.
