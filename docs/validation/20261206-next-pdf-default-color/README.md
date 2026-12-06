# Original PDF foreground default-space candidate

This source branch continues the current qualified cohort `e6a6a05fded712e37f7d72f60434b554123c5bb7`. It does not merge the rejected color experiment ancestry.

## Exact source and original baseline

The original foreground implementation from author source `6a5cc412b28219764a97f9a3af842fa27fc836cf`, previously adopted at `8786296b7a15f4eef48d978878107959e4faf2eb`, is carried onto the qualified writer in `e1b100cc06515a02be5b6b5f7650da380053e767`. The source bindings retain exact SHA256 equality for the entire foreground-aware span sweep, the opaque sRGB source-attribute block, note-default guard, and final-fragment-start marker sampling. The current independently qualified reference index, complete table continuations, strict legacy witnesses, native heading destinations and image orientation remain in place.

The prior actual R1 test cohort ran four unchanged methods: two passed and two failed, with 69 failed assertions (0 unexpected), not a total-assertion denominator. R4 and R5 repeated the same 69 failures; R2 and R3 failed compilation. R6 reduced the assertion count while damaging logical copying, and R7 introduced native structure errors; both remain rejected. The immutable prior packet is `c4210678d129fa3b2fd6456639d2350b8ed2f2aa8d09a758404264f79e9657d5` (42,240,628 bytes). These are historical actual results, not a rerun on the current whole cohort.

## Narrow candidate

`b3ba61e2d622dff1be07353df51868751d2e7082` changes only the explicit black defaults/restorations inside already-colored original blocks to the same sRGB color space as their source colors. A block with no original foreground color retains the original `CGColor(gray: 0, alpha: 1)` path. Numeric source colors, precedence, ranges, marker sampling, glyph/run order, whole CTLine drawing, tags, layout and annotations are unchanged. Page-number gray and table/stroke gray are unchanged.

The retained real native PDF `c4f868939b2f18f28ea33de3ebf836cc1e92aeecd7ba76ccf98fb6e20aa7956e` emits a gray black note label followed by sRGB blue note text, while the original PDFKit assertion sees the black label as blue. This motivates the candidate; it does not prove that the change repairs attribution, especially the separate RGB-to-RGB substitutions.

Apple's primary CGColor API documentation identifies `init(gray:alpha:)` as Generic gray and `init(srgbRed:green:blue:alpha:)` as sRGB: https://developer.apple.com/documentation/coregraphics/cgcolor

## Acceptance boundary

Status at the original source checkpoint: **NOT_RUN / UNQUALIFIED**. The actual run below is now **REJECTED_NO_PRODUCT_INTAKE**.

The original three-method fixture remains SHA256 `0688f20722ab2164f9eaf7e5649e1d3b275c4126524ad82563502a3813563dcb`. The original cross-format fixture remains `e9afb27ea0d2bf76f8054cb7780cce0a86d31b31a02832948fa6abe37bacdad4`. Every numeric/color/copy/completeness/footnote assertion stays active. The original native adapter and exact app ZIP pin are used with the full original PinkhaKit dependency. The inherited runner is byte-exact SHA256 `6cee58cdb194f1b10549d55ad277ffa9dc15126e6654422612037da172f1e388`.

No total number of evaluated assertions is inferred from the failure count. The new gate reports four method outcomes and actual XCTest failures separately.

A fresh external admission controller must bind live ownership, actual memory/process/disk budgets, exact source and private cache before the one four-method native run. No App capture, device, Microsoft Word, long-paragraph work-limit or full PDF-copy gate is claimed. No prior order/ActualText experiment is replayed.

## Actual R1: rejected

The frozen source `3a1c4597d47e7afd0075b583f34b8e093bceb1b2` ran the original four methods on the actual Mac1 Xcode 27.0 toolchain. Native execution ended at **2026-12-06 08:03:47 UTC**: **2 methods passed, 2 failed, with 69 failed assertions and zero unexpected failures**. The cross-format method accounts for 63 failures; the original three-method PDF suite accounts for six. No total evaluated-assertion count is inferred.

All 272 preflight inputs remained unchanged. The one additional postflight input is the genuinely resolved component `Package.resolved`. The original Kit `fc4b0aca`, ZIPFoundation `02b6abe5`, native adapter and both fixture files remain exact and clean. The actual native PID and process group closed with ESRCH and the owned lease is finished.

The native PDF content stream confirms the candidate changed the black note label/default operators from gray `Cs1` to zero RGB `Cs2`. Nevertheless, the actual per-unit PDFKit RGBA JSON and extracted text JSON are byte-identical to historical R1. The candidate is **REJECTED_NO_PRODUCT_INTAKE**; it must not be integrated or described as a color repair. Original RGB-to-RGB attribution failures remain unresolved.

The immutable packet is `5fd3d1501113a227e8ab5aa089bc3e0217e2db675524142a6dc975d91344680e` (25,062,125 bytes), with 924 regular members, 832 verified source/dependency bindings, 766 CAS objects and all 48 actual native product files (31,162,601 bytes). Every member was independently read back after sealing. The packet also preserves the actual historical R1 log/artifacts and the closed R1–R7 packet identity. See `actual-rejected-r1.json` for exact hashes and scope.

The source-publication case-alias failure occurred after the original source push and before native execution. Its corrected canonical docs publication and the original failure are preserved. No test, source assertion, numeric threshold, drawing order or whole-document requirement was changed to obtain this result. There is no additional native run for this docs-only handoff.
