# Revision comparison results and selected pair

Base: `d9ee42e768e41aebd3fc532c888d5d87601a010b`.

## Behavior

The history view previously displayed the controller's most recent change array even after either revision picker changed or a new comparison failed. The consumer now records an immutable exact UTF-8 pair and presentation request identity. It snapshots the original controller's acknowledged changes for that pair, hides a previous pair immediately on selection changes, and rejects late completion/error callbacks after invalidation. Changing a picker or leaving the view cancels only this comparison task; the original busy gate remains set until the read actually settles.

An accepted empty array explicitly reports that the selected revisions have no text or block-order differences. It does not claim equality of all document properties, formatting or opaque blocks. An unrun, loading, failed or cancelled comparison never appears as an accepted empty result.

The original native controller and original comparison algorithm are byte-identical. History RPCs, read authority, naming, restoration, recovery bookmarks, storage and checkpoint production remain original. The separate original controller `previous != current` String-equality admission limitation is recorded, not changed or bypassed by this display-only leaf.

## Verification status

Five genuinely new methods in `PinkhaRevisionComparisonPresentationTests` are prepared against the actually used transient state, including a deterministic suspended-response case, stale failures/cancellation, immutable original change text, exact revision ID bytes/direction and accepted empty results. Native execution and exact App grammar are **NOT_RUN** at this source checkpoint. Existing history/revision tests are not selected for replay.

Mounted history UI, original App typechecking, iPhone/iPad, VoiceOver and actual native restore/save/checkpoint acceptance remain open.

## Exact source SHA256

| Source | SHA256 |
| --- | --- |
| `Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaRevisionHistoryView.swift` | `c12060d9d1bb0b3883a720f59b5875f9f500587ac8cc80dadf96c3ca9428be5e` |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionComparisonPresentation.swift` | `64ab461bfa662a3bc0441e6693f0ab6be057aec3dd77f4071cc59a6e9574f531` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaRevisionComparisonPresentationTests.swift` | `529aac3ff36d87dcc253c59ebebf6cb0bdaa6bda609868b3ad976cf08a44e498` |

## Preserved original boundaries

| Boundary | Bytes | SHA256 |
| --- | ---: | --- |
| `restore_generic_run_and_errors` | 2187 | `96d8945bd59eef2cb4f08483114f8981c9658b2046b9db22c91ee5e4cba3a521` |
| `edition_controls` | 1213 | `002f94bce4abf5bad32f7aa69e95ad1bffd9e590ecc379168b4ab03e706c4db2` |
| `native_history_toolbar_restore_dialog_and_preview` | 4282 | `dd525e4112afaf6018f17b6a046ef54aa2794c766669b3335e5551d756d39a8d` |
| `Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaNativeRevisionController.swift` | 12181 | `dddb6599238cdbceae5a58b4912198006c828462a73d4bf55383b03ea4fbc764` |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionBookmarks.swift` | 7761 | `ca5f074520f81f34451961732262b353cc34244378c547fb86e2f356a11f5471` |
