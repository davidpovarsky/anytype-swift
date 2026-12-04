# Optional loaded-source text differences — component qualification

Asana: `1221180249548307` (IDEA09).
Source base: qualified comparison identity `071cad7bc91a8f28839991f76b5d30b7e1640d0e`.

## User behavior and exact scope

The existing two-pane reader gains an optional per-segment text-difference marker, an explicit count of differing **loaded segments**, and Next difference navigation through the existing scroll IDs. Both texts, edition titles, source references and license labels remain in their original panes. This is a literal text comparison at segment granularity; it does not claim semantic, word-level, whole-chapter or whole-book comparison.

Pairing requires exact UTF8 provider, original stable book, canonical range, profile/generation/range context, and unique matching ordered canonical segment IDs. Missing original provenance, unequal structures, duplicate/ambiguous IDs, missing segment text and known unequal actual languages produce an explicit unavailable state. Original source IDs and text are never normalized or rewritten. Canonically equivalent but byte-distinct IDs that collide in the existing String scroll bindings are refused instead of merged.

## Original retained-excerpt metadata

Actual source inspection found that the original `PinkhaCollectedSource.capturedDocument` supplies an empty language and no actualLanguage. IDEA09 has no known-language prerequisite. The approved display policy therefore allows exact-aligned literal text when language is unspecified and visibly says **שפת המקור לא צוינה**. It does not claim verified same-language text.

Language is never inferred from script, direction, a title, opaque edition identity or raw provider data. Original Transfer, capturedDocument, provider and metadata contracts remain unchanged. The genuine original capturedDocument path is included in a new regression using the two retained original edition fixtures, with its missing language values unchanged.

## Lifetime and cost

The View uses a transient presentation cache keyed by the existing exact pane inputs and both retry generations. Beginning a read retires old results; current-pair lookup hides stale results even before the new task starts. A retired request cannot publish. Failed/cancelled reads never restore earlier markers. After either original guarded pane load completes, the View derives a result only from both currently matched, non-loading documents, using the current pair. This also handles an unchanged pane finishing after the other pane changes.

Comparison runs only after the user enables marking, and at most once for the accepted pair until a read/retry invalidates it. Row markers and Next difference use the cached projection; scrolling does not rebuild the text comparison. Existing source-input validation remains authoritative. Turning marking off and on reuses a still-current result.

## Preservation

Only the existing Comparison View plus a new Core projection/presentation file and new focused test file change. Original Pane/repository/request coalescing, retained-text/selection rules, capture/metadata models, native source producer and the original open-source function remain unchanged. Consumer lifecycle calls are additive to the existing guarded load methods. No new provider call, store, index, export, retention permission or source authority is introduced.

The original fixtures remain byte-exact:
- `PinkhaSefariaGenesis126Miqra20261204.json`: `d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114`.
- `PinkhaSefariaGenesis126Taamei20261204.json`: `f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f`.

Their actual full documents and original capturedDocument projections are reused for new display assertions; no provider call or original accepted method is replayed. Additional synthetic DTO controls test incompatible inputs and ordering, and are not presented as provider observations.

## Qualification status

Implementation source: `2bbb6d33dda6874686afbd018b56161724406c8b`. The implementation commit retains its original NOT_RUN cutoff; this later documentation-only successor records the actual execution.

**Seven new methods PASS, zero failures** in `PinkhaSourceComparisonDifferencesTests`. They cover the real two editions, equal loaded text, actual retained excerpt/unspecified language, incompatible source/language, ordered/ambiguous/missing segments, exact UTF8/niqqud and next-target wrapping, and pair/retry/retirement lifecycle. Existing accepted methods were not selected for replay. Separate grammar parsing of the exact changed App View exited 0; this is syntax only.

Mounted iPhone/iPad controls, VoiceOver, visual rotation/scroll behavior, current native owner, whole App and release acceptance remain open. Component assertions and grammar parsing cannot close these gates.

## Exact source and execution binding

| Source path | SHA256 |
| --- | --- |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift` | `25f5747f637870b0377c7f678b59d6c5b25aa0e99b51c3fe38e78511d1f7bd5e` |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaSourceComparisonDifferences.swift` | `c7a58288f7ad194a25e82f6b0ed6cf37811af6fb6507455c9e8c0f612cd53370` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonDifferencesTests.swift` | `ad95670d3cd8268e486fde4716bcb22a8eb9278304bdfc745f7d075b5ac6e809` |

Execution used Apple Swift 6.4.2 (arm64 macOS), the original full PinkhaKit graph, one job, and the unchanged clean TorahInspectorCore dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. The filter selected only the seven new methods in `PinkhaSourceComparisonDifferencesTests`.

Native execution ran from 2026-12-04T19:20:41.004219Z through 2026-12-04T19:21:31.075139Z. Whole runner terminal: 2026-12-04T19:21:31.307336Z. All **209 input hashes remained unchanged**, and consumer/dependency tracked status remained clean.

| Receipt | SHA256 |
| --- | --- |
| Native seven-method receipt | `a57d4ccd6aa32dff46584be16821b0d07b50703ca8f5f0a200d1e1d2d3307675` |
| Exact input manifest | `7260a90dd8f140917cfe7dbb2a53b5f0ea9add333d76d7e11eade7f7011eb9ed` |
| Native log | `e943a0b101ca5e6d166b13ea59ebadf7b469a63b12b38e4f93d826047e5fabbd` |
| Separate one-file App grammar receipt | `27100327ac808df1394bd6b11f8b4583626b25b831694e9070e758667df402c0` |
| Frozen executed runner | `432fd1db81bb462badc61ecc592ac0238d8e1a9c573165385cb272b60e280272` |
| Actual capacity/ownership admission | `901f12d9f1cd30739bd1ae0b8256efe3844f538381fc4836eb1e86aaa641aa07` |
| Closed eight-member bundle, 18,152 bytes | `ea62774bad7a7d33a9ad8267e69a7b45f362f81c8de2dce8a480889b27d86326` |
| Closed bundle manifest | `80df5ac7fa28b52544c8a4b09f05201fa8e43aab0213a07357c35a48a761f769` |

Fresh admission at 19:19:49 UTC found no active compiler, 45% reported free memory, 92,042,371,072 bytes of free storage, and valid existing cache/pin and storage plan. The explicitly allocated slot was returned to the root worker immediately after reading the terminal result; no further native job was queued by this lane.

The immutable eight-member evidence bundle remains privately preserved on both build and development hosts. Independent development-host readback at 19:26:36 UTC verified every regular member, its exact size and SHA256, as well as the complete bundle. No archive PUT was retried after the separately observed quota failure.

Independent Core/View peer source review found no blocker at this exact source. The original open-source suffix and original guarded pane load bodies retain their recorded byte fences; Pane, repository, capture metadata, choice View and original fixture bytes are unchanged. These component checks do not certify mounted controls, VoiceOver, rotation or scroll rendering, current native owner, physical devices, whole App or release acceptance.
