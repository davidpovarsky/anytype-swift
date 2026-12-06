# Original long body and table paragraphs — qualified bounded layout

## Result

The original PDF writer now accepts the precisely admitted plain Hebrew body profile using its existing bounded CoreText layout. The real 12,430-UTF16 paragraph (12,431 including the original LF) now exports as four body pages and nine table-cell pages in both original modern and legacy paths. Production `AllowUnboundedLayout` remains disabled; every bounded production context stays at most 4,096 UTF16 units.

Actual candidate source: `6000f1e8c7556bfe1381006c61019835f480d307`.
Qualified starting source: `ea0dd43af041775f64839285d201bb6ba374454f`.
Native terminal: 2026-12-06 13:04:08 UTC.

| Phase | Frozen source | Actual result |
| --- | --- | --- |
| Original product baseline | 37d44a0722bf4ed44ea5d5ba48cd8448b6077b29 | Two methods failed with four original complete-paragraph CoreText refusals. Four short controls passed. |
| Original whole-context reference, test only | 37d44a0722bf4ed44ea5d5ba48cd8448b6077b29 | One method passed once; immutable 11,755,666-byte artifact SHA256 9388c530d2efcf0d7d531561fec3bb3849815adafff16275ffd1afbfda27debf. |
| Bounded production candidate | 6000f1e8c7556bfe1381006c61019835f480d307 | Four methods passed, zero failed assertions, zero unexpected failures. The reference-capture method was excluded. |

## Exact implementation boundary

Only `BoundedParagraph.admits` changes in `PinkhaPDFExport.swift`. It retains the original footnote tuple 9.5 / 5 / 1.5 and also admits the exact original body tuple Helvetica 12 / paragraphSpacing 8 / lineSpacing 3. The whole default constructor still runs first. Original scalar, cluster, ordinary-space boundary, paragraph direction, font, uniform-attribute, opaque gray-black and maximum-context guards remain. No drawing, glyph, font/CMap, ActualText, table identity, image, link or footnote renderer is replaced.

The test-only original reference was frozen before the candidate gate. It records all original lines, glyphs, fonts, run status, string indices, positions, advances, matrices, typographic metrics and both absolute origins at actual 487.28×721.89 body and 231.64×709 table geometry. The candidate matches exact non-origin data and the predeclared 1e-6-point absolute-origin threshold. Original planning heights 2633 and 5783 match. Following-paragraph spacing is proved against the whole original final-page tail, including every remaining line, with no one-line rounding surrogate.

## Actual full-document checks

Both real routes include the original long paragraph, a subsequent native 32×16 PNG image, the following linked source reference, a genuine footnote and final text. The table route additionally checks exact ordered Table/TR/TH/TD identity, per-cell original UTF8, a materialized blank cell and an absent cell. The Figure is bound to its exact Document order and actual page/pixel placement between the preceding source and following reference.

All 200 pointed words have real finite in-page/column selections. Original ActualText metadata is byte-exact, all native image pixels are retained, both reciprocal note destinations and the exact external URL are verified. The four short control signatures match the failed-baseline phase exactly. All 13 new unproved body contexts are refused and admit no bounded layout.

**Exact PDFKit copy remains open.** The current artifact records 0 of 200 pointed selections with exact source UTF8 per long route. The existing 804 exact-copy failures and 69 color failures are unchanged and were not rerun or relabelled. Source metadata and glyph geometry acceptance does not establish exact copying, full App/device acceptance, PDF/UA, or release readiness.

## Evidence and resources

The original full PinkhaKit graph and exact TorahInspectorKit fc4 dependency ran on the authorized Mac with one SwiftPM job and no simulator. All 273 source inputs, 417 dependency inputs and the additional immutable reference are unchanged before/after; 38 executed binary members are sealed. The candidate's four methods took 3.031 seconds after the original package rebuild. Native phase wall time 82.384 seconds; kernel maximum RSS 479,395,840 bytes and sampled owned-group peak 357,367,808 bytes. These are scoped observations, not a general performance claim.

Resolve and native PIDs/process groups were independently absent, the own lease was finished/verified, and all four own locks were available at 13:04:25 UTC. Original compiler warnings and the CoreGraphics logged-error diagnostic remain in the raw log; they were not suppressed.

`receipt.json` binds every phase packet, native outcome, source identity and open gate. `handoff-packet.json` identifies the outer immutable delivery. Each nested packet contains the actual original inputs, dependency, executed binary, full logs, raw PDF/artifacts, live resource admission, process closure and a complete hash index. Root handles independent intake and cold archive custody; no broad Asana task is marked complete by this scoped result.
