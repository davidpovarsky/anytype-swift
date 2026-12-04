# Original native history identity — scoped completion, 2026-12-04

## Result

The original `AnyNativeHistoryReader` now compares opaque continuation tokens and account/Space/run/native proof identity by exact UTF-8 bytes. A canonically equivalent Unicode spelling cannot substitute for another scope, hide a changed type/collection proof, or incorrectly stop a byte-distinct continuation. The public historical-version decoder also requires the exact returned revision.

The existing read-only native API, authority calls before and after reads, lease cancellation, size limits, ASCII revision/dataset/object validation, causal order and complete opaque payload retention remain in place. No restore/write path, replacement engine, SDK pin, migration, Journal, editor or release flag was introduced. Cursor `Equatable` now has the same exact identity semantics, so the existing presentation's `usedCursors.contains` consumes the correction without a UI-source change.

Production scope is one original file:
`Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyNativeHistoryReader.swift`.
Regression scope is the existing original test target/file:
`Modules/PinkhaAnyHost/Tests/PinkhaAnyHostTests/NativeHistoryReaderTests.swift`.

## Source and ownership

- Canonical base: `440c5d5664e9cb03827e5496dc0c34c815a12e52`.
- Isolated branch: `pinkha/completion-engine-20261204`.
- Asana scoped task: https://app.asana.com/0/0/1221154986529544.
- Reporter: `completion-engine-6537eafe9cf646db8af3f54096e523ea`, parent conversation `conv-f3d749a0fdc446039333e82411318dfe`.
- Shared21bb was stale; live remote440c was fetched through a private ref and only this clean branch was fast-forwarded. The history product/test files were identical across those bases, last changed by `edf1545f2ebcd1a71d307735a645c779cb9dc3bb`.
- Live PRO02, FINAL01 handoff, FINAL02 reservations, process state and Git ownership were reviewed before reservation. No active Journal, six-root discovery, native producer, CSQLite, original-editor or full App job was taken.
- Native byte identity follows the existing original contract in `AnyNativeFileDurability.swift` and native proof decoders. It does not expand `AnyEditorBlock.validID`'s existing ASCII grammar.

## Actual validation

All runs used the original `PinkhaAnyHost` package and original test target on Mac2, hostname `b9c3396a-d75c-4700-870e-9cb7387c97ae`, arm64, Xcode27.0 build27A266a, Apple Swift6.4. No reduced manifest or fake model/module was compiled.

| Stage | Result | Receipt / raw log |
| --- | --- | --- |
| Original product + initial eight added test methods | Exit1;8 methods failed,28 failures,3 unexpected | `red-result.json`, `red-test.log` |
| Corrected ASCII contract controls on unchanged original product | Exit0;2 methods passed | `baseline-controls-result.json`, `baseline-controls-test.log` |
| Fixed original product, entire affected history class | Exit0;17 methods passed,0 failures | `green-result.json`, `green-test.log` |

**Fixture correction is explicit:** Two initial acceptance tests incorrectly expected Unicode revision/dataset IDs to pass the pre-existing ASCII grammar. They were changed to rejection controls; the grammar and original String sets were preserved. Their initial failure is not counted as a product defect. The other six added methods were unchanged and demonstrated the actual cursor/scope/proof/version-decoder failures. The first raw failing run and original initial fixture file are retained in full.

The final17 methods comprise9 existing affected checks,6 new regression methods and2 new ASCII controls. The nine existing methods reran because their reader boundary/cursor behavior changed. No unrelated accepted suite was re-executed.

The six new regressions cover exact version-decoder matching (both NFC/NFD directions), opaque cursor advance and equality, four continuation scope components, two lease scope components, two foreign current-proof scopes, and changed native type/collection proof across the request. Tests use the original reader's existing scoped transport/authority injection. They are component boundary evidence, not a real network/native-engine or UI journey.

Exact pins were unchanged:
- Swift Crypto3.12.3: `e8d6eba1fef23ae5b359c46b03f7d94be2f41fed`.
- Swift ASN1 1.7.6: `811e7af3a1829600a9bc34e03ff70d2e849c28c7`.
- TorahInspectorKit: `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`.

560 original source-closure files were SHA-256 verified before each stage and after the successful test; `post-test-verification.json` records0 mismatches. Private SwiftPM/download/module caches were used. Original existing dependency Git objects were copied read-only into the private cache, never another owner's mutable build products. Preflight measured83GiB available and48% system memory free; the package used2 compile jobs alongside independently owned builds. No foreign process was stopped.

## Reproducible evidence

Commands and UTC execution times are in the JSON receipts. Raw XCTest log timestamps reflect the Mac's own local timezone.

- Original product SHA256: `097a4c59dd7cdce04d9ae7951190a4b57918a9184386942be552691a1aca3fe8`.
- Fixed product SHA256: `910c67211079c2ba1401305ec85014921506cd9de75f7e87a080b4dbdacf0947`.
- Final test file SHA256: `90170309a0f238cf9242b2ee55c8281296e74e314ddb85b03405d66eb20556ea`.
- Green log SHA256: `9d020e87db65da2ea701d413a64b2814ffde67155015d0b98fc926bd7f8dabd0`.
- Transferred raw evidence archive SHA256: `ab0e804ac4af5dbd8e715ac21f1589cc7b0f4440375f8982e4ede75a0f371488`.
- Google evidence: `/mnt/development/projects/evidence/pinkha-completion-engine-20261204/`.
- Mac workspace/evidence: `/Users/m1/builds/pinkha-completion-engine-f3d749a0/`.

The baseline manifests and original source/test text snapshots permit precise reconstruction from the base commit. The test source copies in this evidence directory use `.swift.txt` to avoid being mistaken for current executable tests.

## Remaining gates

This closes only the source-level history boundary defect. Native history service, cross-client/offline/recovery acceptance, mounted original editor, physical devices, whole App linkage and TestFlight remain their separate current owners' gates. Existing valid Heart/Journal/native ABI evidence was reused by reference and was not rerun or relabeled. No whole-project completion is claimed.
