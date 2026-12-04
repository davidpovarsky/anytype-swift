# Native preservation archives: nonzero Data indices

## Result and source scope

The original preservation decoder now accepts a valid Foundation `Data` slice without trapping or changing the archive bytes. The correction is exactly eight index-arithmetic substitutions in the existing v1/v2 readers. Header/member bounds, complete-consumption checks, hashes, identity bindings, versions, schema, and authority refusals retain their original meaning.

- Base: `75892506cf853c5ed288d6cf04f1762a9044d428`.
- Private publication branch: `pinkha/completion-preservation-reader-20261204`.
- Scoped Asana child: [1221155844586450](https://app.asana.com/0/0/1221155844586450), under E.
- Product: `Modules/PinkhaAnyIntegration/Sources/PinkhaAnyIntegration/AnyHeartNativePreservationArchive.swift`.
- Tests: `Modules/PinkhaAnyHost/Tests/PinkhaAnyHostTests/NativeDirectCapturePreservationTests.swift`; 95 new lines, all original methods unchanged.
- Both paths are downstream-owned and absent from freshly verified official upstream `7f4faf14b1d14274564a182c223d408527ce028f`.

The public entry points accept `Data`, whose slice may retain nonzero collection indices. Apple defines the range API in terms of `Data.Index`; the original Swift Foundation collection is a `RandomAccessCollection`. See [Apple's subdata documentation](https://developer.apple.com/documentation/foundation/data/subdata(in:)) and the [original Swift Foundation implementation](https://github.com/swiftlang/swift-foundation/blob/main/Sources/FoundationEssentials/Data/Data.swift). The native reproduction below establishes the actual behavior on the tested Apple runtime.

The decoder now starts at `data.startIndex + magic.count`, measures remaining bytes against `data.endIndex`, and compares final consumption with `data.endIndex`. It neither rebases nor re-encodes the caller's data.

## Actual native evidence

| Invocation | Actual result | Qualification |
| --- | --- | --- |
| Original decoder, job `48b4b7025708` | Swift test exit 1; XCTest signal 5; no timeout | Full original Host package compiled. One new valid-v2 slice method entered and trapped; no completed test PASS claimed. |
| First fixed-source intake, job `501096f5298b` | Exit 1; signal 5; no timeout | Failed consumer invocation: the old compiled decoder was reused. Both crash reports have UUID `8A3B6477-D5AB-364C-9E1B-EA905214C4A7`. Preserved separately. |
| Corrected compiled intake, job `aab17e47415d` | Exit 0; 3 methods / 10 explicit cases PASS; 0 failures | Actual decoder compilation, distinct binary, unchanged tests and exact source/dependency receipts. Completed 2026-12-04 05:20:41 UTC. |

The original OS report identifies `Data._Representation.subscript.getter` → `restoreCaptured` line 366 → the new valid-slice regression. The first fixed-source run's OS report identifies the same stale binary entering the original historical decoder at line 281.

The first overlay retained archive mtime zero. That concrete incremental-build defect was corrected by refreshing only the changed owned source file's timestamp, with identical SHA-256 before and after. The original test binary was retained privately. No second product edit, test edit, cache cleanup, dependency change, whole-suite replay, or foreign process action followed.

The corrected verbose log records `Compile`, `builtin-SwiftPerFileCompile`, and `Compiling AnyHeartNativePreservationArchive.swift` at lines 140, 142 and 144. The unchanged wrapper's more specific `swift-frontend -primary-file` search reports zero matches; [postflight-qualification.json](native/postflight-qualification.json) explicitly qualifies the actual Xcode builtin compiler markers instead. No test was rerun to change that observation.

New binary UUID: `06DF73BC-FDCC-30C0-BA1B-39A5BDDCC74D`.
Binary SHA-256: `99db6a214be42223dd41085a5ce9fe6a93fce4cf690ffb16417ae98f8265e838`.

### Executed regression matrix

| Method | Explicit cases | Verified behavior |
| --- | ---: | --- |
| `testDirectArchiveRestoresValidDataSlicesWithoutChangingBytes` | 3 | Valid v2 bytes at indices 64, 1 and 4096 restore and reopen byte-exactly, retaining all members/binding and refusing any source/account/write authority. Construction also exercises the original zero-based path. |
| `testDirectArchiveDataSlicesPreserveBindingAndPayloadRefusals` | 4 | Foreign account, corrupt payload, trailing data and truncated payload keep their original refusal errors. |
| `testArchiveDataSlicesPreserveBothVersionHeaderBounds` | 3 | Short declared headers refuse in both versions; a historical closed header with an empty member census remains a binding refusal. |

The v2 capture fixture is the existing explicitly synthetic test fixture. The v1 controls are deliberately malformed inert envelopes, **not fabricated native v1 captures**. The exact historical v1 archive and 182-operation plan are not available on the admitted host; valid retained-v1 acceptance remains unrun. Their original hashes/receipt locator are preserved in [ownership-and-scope.json](ownership-and-scope.json). No original operation was replayed.

## Source and dependency custody

All 565 current source/fixture files were hashed before and after each invocation. Every receipt reports stable source, dependencies and resolved lock. The current three dependency trees were also checked for tracked and untracked changes at final postflight:

- TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`.
- swift-asn1 `811e7af3a1829600a9bc34e03ff70d2e849c28c7`.
- swift-crypto `e8d6eba1fef23ae5b359c46b03f7d94be2f41fed`.

Toolchain: Xcode 27.0 / 27A266a, Swift 6.4 / swiftlang-6.4.0.34.1, macOS 27.0 / 26A428, arm64. This is the real original Host package with its original Engine/Integration/PinkhaKit graph and private existing cache; no substitute module, pin or manifest was introduced.

| Record | SHA-256 |
| --- | --- |
| Original decoder | `7ae154b210a0aad7f7f9c06a5cfc9b69adcaeb02f4b87f7952e4bf5a19f062b9` |
| Fixed decoder | `f43f8a4408365cac74e31859e333b2181479f904c16d3d13f5aed50f1545722a` |
| Unchanged new test source | `4450d6497de25c116cd580f45286be4e184759408b91ed634d8030b491c8f5e6` |
| Original raw test log | `4edd97efbacc7e17ebd93fb71337eff4e3c3d1ae306f87ef67d1e0b89a917a71` |
| Original OS crash report | `fb6306ff79f19f4dfffb2a356496e0a9da9b427bf9497a52f4ef6cade27c2c35` |
| Corrected raw test log | `cfae0a6cfd7610ad3979b13cd64b6d2218a2bea73fff90d2ca3466a332f69c1b` |
| Complete native evidence transport, 127,996 bytes | `87e08e1186790016d33690dcf66369b71ab5d71af291be1269bdd6d4b4c70901` |

## Ownership and remaining gates

Fresh Asana, Heartbeat, remote refs, exact peer file status and actual processes were checked before reservation; the parent accepted the narrow scope. The original PRO02 frozen SDK cohort contains the same original decoder bytes and was read only. Active Journal/Foundation/SSE, native producer, writer, editor, SDK and recovery activation work remains with its original owners. The shared source map has no row for this path at the base; the parent retains map and integration ownership.

This closes the demonstrated decoder-index defect only. It does not claim an actual native capture, historical-store migration, authenticated source session, account restoration, multi-client sync, whole App/UI, device or TestFlight acceptance. All broader E and original producer gates remain open. The parent independently reviews and integrates this leaf into the latest shared descendant without replacing concurrent work.
