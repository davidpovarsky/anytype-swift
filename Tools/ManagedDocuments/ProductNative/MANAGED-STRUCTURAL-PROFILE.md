# Explicit managed structural native candidate

This adds a separate source and artifact selection for the original combined
Heart/Any library. It preserves the retained d527 managed profile and the 061
source profile. It does not set `runtimeQualified` or `keyboardActivated`, and
does not accept the original UIKit structural editor or a production migration.

| Input | Exact value |
| --- | --- |
| Selection | `PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-structural-v1` |
| Native source | `5807ad5d23e7c842bb4c92e58dbee44f4823f2d7` |
| Complete source manifest | `f25296bad3cd81466cc809f1267abc40297132549a050f63a215f1fd9e0eb8f8` |
| Pinned source descriptor | `b1f475ac1adfad36522b65b4fff0a78ca4a56ef49005e9bb528f75f1a02956d2` |
| Source qualification | `9a3efb3d7096661789c46fce79e4a197c8cb2656ec0fee70bf500bc539a057b4` |
| Overlay | `e9b18332292df1eebafeb6983e4af2f68671481e831eb33cbd46d1c90c95de15` |
| Source closure | 5,332 files, 99,612,517 bytes |
| Swift profile | `PinkhaUnifiedManagedStructuralRuntimeProfile` |
| Runtime case | `AnyEmbeddedBuild.pinkhaUnifiedManagedStructuralV1` |
| Artifact | `Dependencies/ManagedStructuralMiddleware/Lib.xcframework` |

The declaration and native controllers share the exact full manifest, native
commit and declared reproducible build date, `2026-12-01`. `AnyEmbeddedRuntime`
continues to require the exact selected build and full native version. A retained
061 or d527 artifact cannot satisfy this new selection. All six affected package
manifests route to the same `ProtobufMessages` library; the unified runtime adds
no standalone `AnyLib` binary. Original resources and ABI validation remain in
the existing build pipeline.

## Source custody and materialization

The immutable source packet lives at
`/mnt/development/projects/evidence/pro02-native-editor-20261201/managed-structural-native-freeze-v2/`.
Its `structural-source-candidate-profile-v2.json` bytes are preserved as
`managed-structural-profile.json`. The profile's source authority and fifteen
cohorts retain the exact executed inputs and original failures. The final native
5807 commit is an evidence successor of the executed b763 source; earlier
qualification is not relabeled as an execution at 5807.

`materialize_managed_structural.py` imports the retained 061 materializer. It
verifies every original base body, exact before/after delta membership, file
modes, archive hash, final full-manifest hash and every output body. It only
writes a fresh sibling directory. The original base source, descriptors and
artifacts remain unchanged.

The installed controllers are `build_managed_structural_apple.py` and
`build_managed_structural_macos.py`, with their corresponding original Go
invocation wrappers. They retain the original Go 1.27.4 toolchain, module graph
and checksum fences, at most two Go jobs, 2 GiB Go memory target, exact original
native dependency archives, symbol checks and one combined Go runtime ABI. The
macOS framework permits only the original five canonical framework symlinks.

The Apple owner materializes the exact new source, supplies the controller's own
SHA, then produces each required slice once in a distinct
`notebook-managed-structural-v1-...` root. Producer scripts do not run at source
intake or import. The original framework generator requires its separately
owned explicit selector-map update before it can use this profile.

## Acceptance status

This source checkpoint is not an Apple artifact receipt. Native structural
foundation, HTTP, current-read style projection and the affected two-peer test
have their own exact receipts in the source descriptor. The two new Swift Host
style tests passed separately at be156. Neither result substitutes for a new
Apple library build, native scoped-consumer execution or the actual original
UIKit structural journey. Those results must name this profile and their actual
binary hash. The current flat original UIKit journey intentionally retains d527.

Reverting this additive selection requires choosing the previously retained
profile and its matching artifact. It does not rewrite, downgrade or migrate a
user database. No user data is included in this source packet.
