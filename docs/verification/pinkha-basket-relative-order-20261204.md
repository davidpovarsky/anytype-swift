# Relative source-basket ordering — component implementation

Source base: `d9ee42e768e41aebd3fc532c888d5d87601a010b`.
Asana child: `1221179764330209` (IDEA01).

## User behavior

The basket displays filtered rows. Its Move up/down actions now derive their boundaries and neighbor from those visible rows. The row action captures source and neighbor UUIDs synchronously before its Task; the existing repository resolves both against a fresh metadata read. A disappeared source or neighbor fails instead of reusing a stale numeric index. Removing the moving row before calculating insertion handles either direction and preserves every other row's relative order.

An already adjacent order returns without rewriting metadata. A real reorder uses the original save and compare-and-set path, including cancellation and unknown-field guards; a conflict is surfaced without a blind retry. Ambiguous relevant UUIDs are refused. The existing numeric-index API remains available unchanged.

## Boundaries

Only the existing Workspace View/Model, additive relative-ID API in the original ResearchRepository, and one new test file change. Original repository source is byte-identical after removing the two additive declarations. Original native metadata store, owner, CAS implementation, canonical association policy, model mutation/read envelope, source fields and all retained T2/SDK/Journal authority remain unchanged. No new persistence or index is introduced.

The focused tests use the original repository through its existing metadata protocol and the original canonical association collection policy. The protocol fixture exercises races and cancellation; it does not stand in for a native owner or certify App/native writes.

## Qualification status

Implementation source: `a9ed6817878a4375f8f4a9b0795292c37a5a80fb`. The implementation commit records its original NOT_RUN cutoff; this separate qualification adds the actual later execution.

**Six new methods PASS, zero failures** in `PinkhaResearchRelativeSourceMoveTests`: visible-neighbor and both-direction ordering with payload preservation; a queued intent after another window reorders; vanished/ambiguous captures; original CAS conflict preservation; unknown metadata/no-op behavior; cancellation before CAS. Existing accepted methods were not selected for replay. Separate grammar parsing of both changed App files exited 0; this is syntax only.

Mounted iPhone/iPad context-menu behavior, native owner/Undo/ACL acceptance and whole-App acceptance remain open. Source inspection and package tests are not those gates.

## Exact source and execution binding

| Source path | SHA256 |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchRepository.swift` | `055f72960e8e4250f3f528db66eb8c0443754dd9fc2c8df1946ad05d54b157ef` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | `c37ffe22a523bae84cccc4f737b4e6fe6e7044631e4631c06dbb3ae1d48b2a37` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | `5861deb08c8bd2f22896d5091f3fc0acf211eb6d76e0590d76d1237dd131eb1d` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchRelativeSourceMoveTests.swift` | `f1762d733bccefa8f70fa904026b794730f454996c53f03cbbbc1c6bf42b30d3` |

Execution used Apple Swift 6.4.2 (arm64 macOS), original full PinkhaKit graph, one job, and exact unchanged TorahInspectorCore dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. Native test command selected only `PinkhaResearchRelativeSourceMoveTests`.

Native execution: 2026-12-04T18:52:41.329792+00:00 through 2026-12-04T18:53:26.662368+00:00. Whole runner terminal: 2026-12-04T18:53:27.193859Z. All **212 input hashes remained unchanged**, and consumer/dependency tracked status remained clean. The original repository tests were compiled as part of the original package but not executed by this filtered run.

| Receipt | SHA256 |
| --- | --- |
| Native six-method receipt | `9c8ee3aee6a7ef508968dd4443e89829fec2062465852e1a5f66f5162b4f2d02` |
| Exact input manifest | `5c407c87c2fbade5f6d3c43cc951588dc7d0161f7d5ff88c97e47609a71a2b93` |
| Native log | `30fee998643705f2deb2d692a0e711ef6b1f261d4dab3b174fd20adca0a50fbc` |
| Separate two-file App grammar receipt | `6a90916c79279e38e22079bd45fbf3cc4a10bf192cf7321c1f4071bcda0aba4b` |
| Frozen executed runner | `fe3a930943ba0f5866fd73ab9b7bcdd8ec089c6bf66bfb2d564dbef670098bd2` |
| Actual capacity/ownership admission | `60b893e0233c33e5871836dd990f7971be204abb05d0f7e5e3d82e56d131cbfc` |
| Closed nine-member bundle, 18,026 bytes | `e08e639be70f1950bdcf88432c84396ecafe1db79ac57507230f88665b913655` |
| Closed bundle manifest | `b16842520d4bb7f692ef2b1649d7416b76670cdd965dcb3e2f70c30a1caee98f` |

Fresh admission at 18:52:11 UTC found no active compiler, 45% reported free memory, 100.64 GB free storage, valid existing cache/pin and successful storage plan. The slot followed the export worker's explicit terminal handback and was returned to the root worker immediately after reading this terminal result.

The closed bundle remains privately preserved on both build and development hosts. Independent development-host readback at 18:55:20 UTC verified all nine regular members, their exact sizes and SHA256 values. An initial relay verifier stopped before creating its destination because its old one-file parser manifest count had not yet been updated for the two App files; the corrected count was verified against the unchanged original bundle. No native execution was repeated. No archive PUT was retried after the separately observed quota failure.

Root independent source review found no blocker in the relative-ID/CAS boundary. These component receipts do not certify mounted App, native owner/Undo/ACL, multi-client atomicity, iPhone/iPad interaction, physical-device or release acceptance.
