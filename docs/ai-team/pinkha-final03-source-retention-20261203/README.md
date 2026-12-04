# FINAL03 Torah source-retention operations

This handoff proposes **six updates to existing rows and zero new rows** in `docs/any-engine-port/SOURCE_REFACTOR_MAP.json`. It does not apply the shared map, alter product source, or grant semantic/native/UI acceptance.

## Exact reference and scope

The reference is commit `43b18e5daf5019261cfbaaf620aa326740bb1a25`, tree `293db9b944bbd7c4542d53ac077e52c02144225e`, map blob `c076e4c5b1078140ae2b116ff7a042ce72aaa9ae` with 164 rows. The original five proposals come from `docs/ai-team/FINAL03_SOURCE_RETENTION_20261203.json`. Their Session hashes are refreshed to the actual integrated successor; the earlier proposal must not replace current cold-prepare, exact identity, T4, or formatter changes.

| Existing row | Current application/package blob | Current shared source |
| --- | --- | --- |
| AnytypeTorahNotesService | `432fdd0539c1bd4996d8d3398b434e57bd39f5ad` | Contracts `6cdaa7ef22e99d8b11536b28738c7f19a878346c` |
| TorahEditorSession | `e9b330fb6317b108abb6f77bf924a55617da6326` | Session `06f5ff492f043343afa5422687cb19560a72355d`; formatter `5ccd6e9b1ea89944fc2a1266bdfe6494f7c26efa` |
| PinkhaKit Package.swift | `39f794e7afc4e4802c0d571d24e82e6f6825681c` | Existing original Kit revision `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` |
| TorahSourcesSearchView | `d4eb078d09ad3b8952b7e7f853f3e8b2d5035f88` | None added |
| TorahEditorHostModifier | `eb5bab72213b01a3357584256e3e514cbc2e7794` | None added |
| TorahSourcesSearchPresenter | Unchanged `744fef52142f93425f1e1f3c78e8c2f73dd0af3f` | Presenter `749e373d3a025935853a9f3042e0d308a8f81d21` |

The sixth row is an explicitly approved additional observation outside the original remaining sixteen proposals: the application alias is unchanged, but the mapped shared presenter is stale. The formatter is one additional shared-source entry inside the existing Session row, not a new map row. Hanlin, ProtobufMessages, and FINAL02's editor rows remain with their owners.

## Review and limitations

The notes/service/session/search/host changes are substantive behavior changes in the original implementation: canonical source identity, current-Space projection, exact block navigation, provider selection, original registry/account lifetime, cold preparation, and retired callback fencing. Their description does not claim unchanged behavior or a new duplicate index, store, Inspector, or chat.

The complete Package.swift comparison proves that the sole difference from the mapped predecessor is the already-integrated `6da2` to `fc4` Kit revision literal. Both full-file forward and inverse comparisons are exact. This packet does not change that pin or resolve the package.

The integrated Session differs from the tested `aec6079a598a7b9bc75e8047d797ca0848cbc078` Session only by replacing its inline formatter with the peer's public typealias. The remaining Session bytes, including the T4 and cold-prepare changes, are exact. The extracted formatter has additional label/style behavior; it is pinned and explicitly excluded from any byte-identical or inherited runtime claim.

Historical validation arrays, baseline blobs, inherited sources, and reason prefixes are preserved verbatim. In particular, the original host's eight-byte Notes append and earlier Kit pin histories remain historical statements; appended review describes the later substantive changes without rewriting their scope.

## Apply contract

`TORAH_RETENTION_OPERATIONS.json` provides complete expected and replacement rows, row identity keys, SHA256 digests, and current product/shared-source bindings. Match by `kind`/`from`/`to`, not index. Require the expected row and current source blobs before replacing that row. If a replacement row is already present, treat it as an idempotent no-op. Review any changed affected row instead of overwriting parallel work.

The in-memory application keeps 164 rows: six updated, 158 unchanged, zero added; all top-level map metadata and historical row evidence remain unchanged. No shared map file was written. `TORAH_RETENTION_EVIDENCE.json` records exact source hashes, original proposals, bounded diffs, comparison results, and the preview digest.

## Acceptance status

No resolver, compiler, native build, product test, or acceptance gate ran for this documentation task. Existing source-bound R4/cold/T4 receipts remain in `docs/ai-team/pinkha-final03-inspector-20261203/README.md`; the packet neither repeats them nor promotes them to later formatter, mounted UIKit, full-App, signed App Group, physical-device, offline, or cross-app acceptance.
