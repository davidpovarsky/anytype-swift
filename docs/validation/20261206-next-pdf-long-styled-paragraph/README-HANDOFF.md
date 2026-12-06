# Original long styled BODY and table paragraphs

## Qualified scope

This change extends only the original PDF writer's bounded BODY/table-cell admission for the original Helvetica 12 pt, paragraph spacing 8 pt, line spacing 3 pt profile. Each run must use exactly one of the four existing native font-factory results (regular, bold, italic, bold italic), with at most the original single underline and strikethrough attributes. The original complete-paragraph constructor is still tried first. Production does not enable unbounded CoreText layout.

The 4,096 UTF16 context limit, exact source offsets, eligible Hebrew/pointed-text/ordinary-space boundaries, black foreground, RTL/right alignment, zero indents and unknown-attribute/link exclusions remain. The original 9.5/5/1.5 footnote admission is unchanged. All 26 previously qualified exclusion inputs and their two methods remain byte-identical.

The original long styled body and table now pass genuine source, canonical structure, image placement/pixel, real footnote and reciprocal-link checks. The original writer continues to perform all shaping, page planning, drawing and tagging. No replacement renderer, normalized source, replacement glyphs, altered fonts or CMap repair is introduced.

## Actual native evidence

These are separate source-bound phases, not a claim that all six methods were replayed on the final source.

| Phase | Executed result | Source and significance |
| --- | --- | --- |
| baseline-r1 | 0 methods; compile-only failure | b779; a new diagnostic CF cast did not compile. Full original failure retained. |
| baseline-r2 | 2 FAIL, 4 failed assertions | adcadc; original complete CoreText layout refused the long styled body/table in modern and legacy modes. All short original document/decoration controls passed. |
| original-oracle-r1 | 1 PASS | adcadc; one separately authorized, finite TEST-ONLY original whole-context capture. Production writer unchanged. |
| candidate-r1 | 0 methods; compiled-only selector miss | 5b9; compiler succeeded, installed SwiftPM selector matched no methods; controller correctly rejected acceptance. The 38 compiled-only products are labelled separately. |
| candidate-r2 | 4 PASS / 2 FAIL, 116 failed assertions | 5b9; genuine long-body/table methods and both old 13-case methods passed. Two new fixture premises failed. All raw outputs retained. |
| candidate-r3 | 0 methods; compile-only failure | bc92; new NSRange/CFRange diagnostic/comparison expressions failed type checking. |
| candidate-r4 | 2 PASS, 0 failures, 0 unexpected | 04da; only the two corrected new methods ran. Product and the four successful R2 method bodies are unchanged. |

R4 ended at 2026-12-06 15:04:18.999742 UTC. Each phase binds 276 original source inputs and 417 files from the original pinned TorahInspectorKit dependency. Candidate runs additionally bind the immutable original oracle. All before/after inputs remained stable. Own resolver/native PID groups, leases and four locks were independently reconciled.

The original oracle is 28,068,934 bytes, SHA256 \`53b2d7f0b8d18f4bc2ebe84820e433292b83f9268f8305c488e5601b6b569778\`, captured from the unchanged baseline, never from candidate output. Its observed body geometry is 487.28 × 721.89 pt, four pages, planning height 2723 pt. The table-cell geometry is 231.64 × 709 pt, nine pages, planning height 6035 pt. Full native font descriptors/traits/fallback fonts, glyphs, string indices, positions, advances, run matrices and line metrics are recorded.

R4 compares all native records to that oracle, retaining exact glyph/run/metric comparisons and the predeclared 0.000001 pt origin bound. The complete final-page original control verifies end spacing and following-paragraph placement. All 26 modern/legacy glyph-and-decoration crops compare every RGBA byte at fixed 2 pixels/pt with zero changed pixels; the immutable original geometry and fixed 1 pt margin determine each crop.

## Why the new fixture premises were corrected

R2's original short painting control ended the paragraph with LF at a physical page break. Native PDF draw operands show that this legitimately changes the last line's underline/strike endpoints even when all text matrices and glyph records are identical. For example, the first body page's underline starts at 61.64328 pt in the continuing paragraph and 58.3093 pt in the terminated control. Those exact endpoints explain the retained last-line pixel differences.

The corrected control includes precisely the next complete line from the immutable original oracle. It remains at most 4,096 UTF16 units, the default whole constructor must accept it, and the actual original-writer trace must report boundedParagraphs = 0. Every first-page native record is checked against the same immutable oracle before comparing the unchanged whole crop. Final-page controls remain genuinely final. No tolerance was widened and no pixel was excluded.

The table header's original gray fill is visibly [243, 243, 243, 255] in the retained sRGB bitmap. Counting every nonwhite pixel as glyph ink incorrectly counted this background at the crop edge. The correction retains the raw nonwhite count, independently measures the original white/header/border palette, checks native corner pixels, and requires real opaque-black ink with interior bounds. Full RGBA equality still covers every background and antialiased pixel.

All 21 original new-style inputs remain present. Four NSNumber source initializers (Boolean true / floating 1.0 for underline and strike) are actually consumed as canonical CFNumber integer 1. R2 records that native fact. R4 requires lossless, nonfloating integer 1 over the entire attributed range, equality to the original explicit integer input and full output equivalence. Four additional genuinely consumed fractional 1.25 / negative -1 values retain unsupported-value coverage. The actual result is 21 unsupported refusals plus four supported canonical-integer controls. Refusal counters advance only after a real unsupportedBlock error.

The two later compiler fixes only serialize NSRange as its location/length and compare CFRange's location/length separately. The public inverse proof restores the exact prior bc92 fixture. No product code, fixture input, numeric tolerance or assertion intent changed in that correction.

## Preserved limits

The broader PDF task remains open. The original 804 exact PDFKit UTF8 copy assertion failures and the original 69 color assertion failures remain unchanged and unqualified. App/device/TestFlight/release acceptance is not established here. Mixed, colored, linked or otherwise unproved long contexts, including styled long footnotes, remain excluded.

The raster evidence qualifies the original glyph/decor regions defined by the immutable oracle; it is not an all-pixel comparison of unrelated page furniture outside those regions. No Word or DOCX reader claim is made.

## Evidence layout

\`receipt.json\` identifies the immutable outer packet, its complete readback and exact member names. \`handoff.json\` contains all seven phase tuples, actual methods and source/dependency/binary map guidance. \`packet-index.json\` is the exact outer manifest: its \`files\` dictionary indexes every relative regular member except the manifest itself.

The outer packet contains seven unchanged phase packets and all controller, selector, compilation, native failure, pixel/native-operand, input, process and publication evidence. Each inner packet has its own \`manifest.json\`, complete source/dependency bytes, native logs, original PDF/RGBA artifacts, phase source bindings and closure receipts. Executed and compiled-only products are explicitly separate.

Execution source: \`04da28721be31819bf4bd8bddd3b558287a20d82\`. The final documentation leaf does not change any executed source input.
