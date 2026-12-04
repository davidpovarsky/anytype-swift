# Comparison identity for updated captures

Base: `a62be8ec44e2a530db9d5defecf9ffe80ca3b7f0`.

## Behavior

The selected capture UUID remains the user's choice. The comparison's task and pane identity now separately describe the original source read and captured display inputs. Replacing a canonical source or retained excerpt under the same UUID hides the old pane immediately, starts the existing load path, and rejects opening the previous input. Old read completions retain the existing generation fence. A task already cancelled before admission cannot clear the current pane.

The key uses the original resolved selection ID and original source context, plus exact UTF-8 provider/reference and retained payload fields. It does not serialize or copy whole retained text to compute equality. Custom choice labels, grouping, collection time and transfer retrieval time do not change actual read/display inputs, so those edits preserve the pane and scrolling.

The original Inspector repository still owns source reading, caching and request coalescing. UUID choice, source resolution, captured-document construction, permissions, source retention, native navigation and package dependencies are unchanged.

## Verification status

The implementation and four new original-repository/pane methods are prepared. Native execution and the exact App grammar parse are **NOT_RUN** at this source checkpoint.

The methods cover one UUID changing canonical reads, late completion and cancelled old admission, byte-distinct captured text/metadata/source-generation identity, and display-only changes preserving the request. The six existing accepted pane methods remain byte-identical and are not scheduled for replay.

Full App typechecking, a mounted sheet receiving changed parent data, rotation/scrolling, VoiceOver and device acceptance remain open. Original repository cache/authority contracts are preserved; this component does not claim to requalify them.

## Source SHA256

| Source | SHA256 |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaSourceComparisonPane.swift` | `99f14464bd5e10ecfe8ad7445abc694b769256f157d65a7431a047c4349a66f3` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift` | `cd67cdbf2def8418ea03d382ee538674cb8ca1823b6bceb57230c42ed185ed4f` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonIdentityTests.swift` | `740046d51394332ded890e2473b30c3dfeb85668ec4e72d2173a7f2d8f8aa674` |

## Preserved boundaries

| Original boundary | Bytes | SHA256 |
| --- | ---: | --- |
| original_reader_generation_tail | 697 | `80cbb1828d9d4cabe05e15009eed2c31ef91a2b994aa40376aa8eaff963963b2` |
| original_view_body_and_choice | 5583 | `c348acebffc13379696cace8214dfc80c0d72aaf7ed9cc0d8b7c28b5843dce4a` |
| original_reading_selection_open_tail | 272 | `7dd8dae903d1a92f433e2043f26dca3c8fc16186d1f73fb8d643454361f86fea` |
| original_invalidation_tail | 236 | `e80e359adfe5a2da73787ad18e2d9298d44a22cbec47e01c6e503b89993d19c4` |

Original six-method test file SHA256: `210202f89ab3f83779da2360b2aab8580a566bb0890c794a264f6a6b073e266d`.
