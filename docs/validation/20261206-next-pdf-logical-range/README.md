# Logical UTF16 geometry measurement

## Exact correction and evidence

The original R3 full-footnote test measured each logical NSString UTF16 offset with `PDFPage.characterBounds(at:)`. The independently retained original-PDF inspection showed that those numeric native character indices identify different content in these PDFs. The native index/center mapping itself is reciprocal, so this is a correction to the measurement's index-domain assumption, not a declaration of a platform defect.

Only the `wordGeometry` helper now obtains each unit's bounds using the documented original `PDFPage.selection(for: NSRange(location: offset, length: 1))` and `PDFSelection.bounds(for:)`. Each unit remains a separate selection and all original rectangle component comparisons retain their 0.05-point threshold.

The original strict method body, both whole-word exact UTF8 assertions, all source/footnote/reciprocal-link assertions, original 200-unit paragraph, iteration counts and product writer/helper bytes are unchanged. The added unwrap fails if a logical unit has no native selection.

## Independently bound evidence

- Executed read-only source: `c215580c832d7141dd7280fd126d80d8618e873f`; public handoff `87d60bc936ea6deb684fe35b7e325baed22c8318`.
- Original packet: `010d59e2399ed9d3572fb0bfe460931a99546cb417933552151d7e2ff51ed080`, 51 regular / 50 indexed.
- Root independently verified every member, 11 input/source bindings and five installed headers, both native exit-0 phases and exact own-process closure. Original controller exit 125 and its 16 native diagnostic lines remain retained.
- Root proof: `/Users/m1/builds/pinkha-next-255b921a/evidence/pdfkit-index-verification-20261206/root-verification-r2.json`, SHA-256 `f5090ced877d3b20d724dc9c5e8c678e5038af7e7332356dea6f2523eb3291d4`.
- Full raw native JSON: `03f1af786b2ce4d28a1fc7f5a9afe05706d4632f76b8a6156333cafc95f78139`.
- Each long mode supplies 6,400 original logical-range rectangle comparisons. None exceeds 0.05 point; maximum delta is 0.000004999999973165359 point.

## Frozen failures and qualification

Historical R3 remains 4 PASS / 2 FAIL with 12,190 failed assertions. The original strict method accounts for 12,188 of them: 804 exact-copy assertions and 11,384 geometry assertions using the old numeric-index assumption. The separately corrected new spacing fixture has its own genuine controls and native receipt; its result is not relabelled as an R3 success.

All 402 pointed words still have a different sheva/dagesh scalar sequence in the retained PDFKit extraction. This correction neither normalizes that content nor changes its exact-copy expectation. A meaningful native verification of the original strict method follows source review and fresh resource/owner admission. This source-only publication is **NOT_RUN** and does not qualify complete PDF copying, colors, App, device or the full product.

## Scope and custody

Exclusive paths are the original test helper and this new documentation directory. Product `PinkhaPDFExport.swift`, `PinkhaPDFLegacyStructure.swift`, fonts, rendered streams and existing PDF artifacts are untouched. The proposed local ActualText stream extension remains unimplemented and unallocated.

The fresh 11:34–11:35 UTC Asana, Development Heartbeat, GitHub and Mac1/Mac2/GCP ownership audit is retained in `ownership-audit.json`. Historical dirty trees and every missing/denied GCP registration remain protected/UNKNOWN. Claim `1221199720022175`; conversation `conv-255b921ab603498188a57fe1ea49dfdb`; real agent `agent-ebb7b5e133444fe2b05edab1e3730b6d`.


## Actual native handoff — 6 December 2026

The once-executed original strict method on `4eb5b6a8af97400e41551a61ae895df463362fb4` ended **FAIL: 804 unchanged exact UTF8 assertions; zero geometry failures; zero unexpected failures**. Source inputs 272 + Kit 417 remained stable, and all 38 executed products and own process closures were retained. See [HANDOFF.md](HANDOFF.md) and [native-result.json](native-result.json) for exact result, custody, packet hashes and remaining open gates. The earlier source-only NOT_RUN statement above is retained as the historical publication state.
