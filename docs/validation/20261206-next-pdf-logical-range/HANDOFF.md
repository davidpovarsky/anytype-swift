# Original PDF logical-range measurement handoff

## Actual result

The original strict method ran once against source `4eb5b6a8af97400e41551a61ae895df463362fb4` and ended on 6 December 2026 at 11:44:44 UTC: **1 method FAIL, 804 assertion failures, 0 unexpected failures**. All 804 failures are the unchanged exact UTF8-copy comparisons: 402 from `page.string` at fixture line 60 and 402 from whole-word `PDFSelection.string` at line 62. The method must not be reported as passed.

There were **zero geometry assertion failures** with the original 0.05-point threshold. The original 200 pointed words, every logical UTF16 unit, three pages and two reciprocal links in each modern/legacy mode remain covered. The actual native log records UTF16=12430, pointedWords=200, pages=3 and reciprocalLinks=2 for each mode. No source text was normalized or replaced.

## Why this measurement changed

The independently verified prior inspection showed that numeric `characterBounds(at:)` indices identify different content than logical NSString UTF16 offsets in these PDFs, despite equal string/count lengths. The helper now obtains each original logical unit through `selection(for: NSRange(location:offset,length:1))` and reads that selection's bounds. A missing selection is an assertion failure. The independently retained inspection compared all 6,400 original logical-unit rectangles per long mode; none exceeded 0.05 point. Root proof SHA-256: `f5090ced877d3b20d724dc9c5e8c678e5038af7e7332356dea6f2523eb3291d4`.

Only this map in `wordGeometry` changed. The strict method body, all whole-word exact UTF8 assertions, original unit/word counts, finite/page-bound checks, reciprocal links and thresholds remain unchanged. Both independent source reviewers cleared this scope before native execution.

## Exact source and real execution

- Fixture correction: `89c49a375a6c728761c707fc621923d3bbc92da0`.
- Qualified root consumed by normal merge: `da921415da2e938afbd7262df253bb8c97d8baab`; merge `d43a80feca685f4bc9d6ee94898645ba90b2fc27`.
- Executed source: `4eb5b6a8af97400e41551a61ae895df463362fb4`.
- Full original PinkhaKit package; original Kit dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`; 272 source inputs and 417 dependency inputs stable before/after.
- Xcode.app 27.0 / original Swift 6.4 toolchain on Mac1; jobs=1; no simulator or substitute package.
- Filter: `PinkhaPDFBoundedParagraphTests.testOriginalSinglePointedFootnotePreservesFullSourceGeometryAndReciprocalLinks`.
- Native test and controller exits: 1. Resolve exit: 0. No expected-failure masking.
- 38 executed native product files sealed and independently read back.
- Captured resolve/native PIDs and process groups returned ESRCH. The managed lease is finished with exit 1; all four own locks were independently available.

The product writer remains SHA-256 `93c00a6d55b80da34718667c40b398fa334c781622f3b63538a780e0a37f96bb`; the legacy helper remains `ba33efc5b61977fbfd9bde9fc615a7d0e959cc4d39420de882a5892b5f19eb68`. No drawing operands, fonts, CMaps, metadata contract or glyph positioning changed.

## Immutable evidence

Packet: `/Users/m1/builds/pinkha-next-pdf-logical-range-255b921a/delivery/pinkha-pdf-logical-range-native-20261206.tar.gz`

- 11,047,462 bytes; SHA-256 `9c56dbebfd046d01e778d18aa927c626c4a90223118a81e58f2de9e3cefa4ea4`.
- Manifest: `pinkha-pdf-logical-range-native-20261206/manifest.json`, SHA-256 `eb8bfcc498543f9e8b6bc32a3f96e670fbc635377d4ce4d762d32690a2682248`.
- 765 regular members; 764 indexed and all read back.
- Includes all source/dependency inputs, 38 executed products, four actual PDFs, full native log, resource admission, original failure messages, original strict fixture preimage, actual controller, exact source receipts, the resolved pre-dispatch sparse-path preparation error, captured lease and closure proof.
- Actual result SHA-256 `0b9191b5047e0ae0ca25d2bdd1cf9aff8bf30d87ad961e5fe2ae21d65451ff52`.
- Raw native log SHA-256 `31418823b2192e38ab6055271441d45cc6c23ed1dcc7db7ce88e9b606118a09e`.
- Independent failure-class/closure reconciliation SHA-256 `6cecb4c7b71b8fa3d04cf97990378b5337f0b49969d4ad5e2b5aee3707e2bc5e`.

The earlier R3 remains **4 PASS / 2 FAIL, 12,190 failed assertions**, including the original strict method's 12,188 failures (804 exact-copy and 11,384 old numeric-index geometry failures). Neither history nor its PDFs were rewritten or reclassified.

## Remaining work

Exact scalar-order copying remains failed: extraction reverses the source sheva/dagesh order. Color, whole App, device and release gates remain open. The proposed original-writer semantic metadata route is not implemented or qualified. Existing dictionary-only ClassicPDF completion contracts remain unchanged.

This handoff is a measured correction to the test's index domain plus an honest remaining-copy failure; it is not complete PDF acceptance. No further native replay is required merely for custody or publication.
