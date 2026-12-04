# Revision comparison results and selected pair

Base: `d9ee42e768e41aebd3fc532c888d5d87601a010b`.

## Behavior

The history view previously displayed the controller's most recent change array even after either revision picker changed or a new comparison failed. The consumer now records an immutable exact UTF-8 pair and presentation request identity. It snapshots the original controller's acknowledged changes for that pair, hides a previous pair immediately on selection changes, and rejects late completion/error callbacks after invalidation. Changing a picker or leaving the view cancels only this comparison task; the original busy gate remains set until the read actually settles.

An accepted empty array explicitly reports that the selected revisions have no text or block-order differences. It does not claim equality of all document properties, formatting or opaque blocks. An unrun, loading, failed or cancelled comparison never appears as an accepted empty result.

The original native controller and original comparison algorithm are byte-identical. History RPCs, read authority, naming, restoration, recovery bookmarks, storage and checkpoint production remain original. The separate original controller `previous != current` String-equality admission limitation is recorded, not changed or bypassed by this display-only leaf.

## Verification status

Implementation source: `c63397ab0eccce41bacaf44ae47fc10b8f012fae`.

The original full PinkhaKit package passed **five new methods / zero failures** on Apple Swift 6.4.2, arm64 macOS, on 2026-12-04. Native start: 18:33:06.296419 UTC; finish: 18:33:53.271327 UTC. The run used jobs 1 and the existing isolated package cache. All **212 recorded inputs** remained unchanged; the original TorahInspectorKit dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` and both checked source trees were clean. Existing history/revision methods were not selected or replayed.

The five methods in the genuinely used `PinkhaRevisionComparisonPresentationTests` state cover:

- Selected-pair changes immediately hide the old immutable original text.
- A deterministically suspended older completion cannot replace a newer pair.
- Failure, cancellation and late errors cannot retain or replace rows.
- An accepted empty comparison differs from not yet compared, with duplicate admission refused.
- Native revision ID bytes and Before/After direction remain exact.

The exact App history View passed one separate Swift frontend grammar parse, exit 0. This is syntax evidence, not whole-App typechecking or mounted history acceptance.

Fresh admission at 18:32:22 UTC recorded no active compiler, 42% free memory, 101.87 GB free disk and a successful storage plan. The existing own-cache, original dependency, source-stability and jobs 1 gates were preserved. The exact runner and admission receipt are retained in the private evidence bundle.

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

## Evidence receipts

| Artifact | SHA256 |
| --- | --- |
| Native receipt | `2323727c5fe0e4c4e94af843bfd289ae28991f1c11b090a49529a630eca20990` |
| Native input manifest | `eb425976a29567d4b6c79b30f4a37d38a066fb2ce50ff62a0cc175d98176ad76` |
| Native log | `9eb1f7f48773691047fb218007b88abec0b9f9f2ef238dceee4741b771832cc2` |
| Separate App grammar receipt | `8694394cb46567bb464e49fafc0ceda91c9b8787db92426e465af42e84c8e7d0` |
| Eight-member bundle manifest | `b6189d4ba7b47f772e28332fe0ca66513f11d33a3d4d41781bdad21f357c2f88` |
| Private evidence bundle, 17,849 bytes | `9b9d60d1513d97e889679b421e0f645dfe633c3640f9f8009c39bd265f64f32c` |

This public record contains no private logs or source-machine credentials. Encrypted archive upload is not claimed; the coordinating owner retains the recorded Drive quota failure.

The build-Mac bundle and independent development-server copy were both read back. All eight members were verified against the member manifest on the second host at 18:35:17 UTC. Frozen runner SHA256: `afdb64633f421689d0343f5293712e78a728f86e3dc566a5f38aa27b3e6c6fc6`; admission SHA256: `e64b284e87d21ae912277aaf6641b6fb9f140f4734b112b4ba915f3fc5ff0006`.
