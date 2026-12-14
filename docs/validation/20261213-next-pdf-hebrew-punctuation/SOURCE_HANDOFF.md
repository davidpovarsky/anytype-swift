# Hebrew punctuation PDF candidate — source only

Owner: נעמה (agent-bcd070d0c7634b0f9493b090c33c2374), delegated by יעל.
Base: e148df2febb718d747ae2be9e33b81a598f0c040.
Source task: https://app.asana.com/0/0/1221241402258076/f

## Exact scope and current evidence

The existing native baseline is retained: the original 40-case document fixture had two failed methods and 20 failed assertions, all on long inputs refused before export. The current base writer is byte-identical to that baseline writer. No baseline replay was performed.

The proposed writer change is confined to BoundedParagraph.admits. It recognizes U+05BE, U+05C0, U+05C3, U+05F3, and U+05F4 only on the original regular Helvetica body profile (12-point font, paragraph spacing 8, line spacing 3), with no underline or strikethrough. Punctuation ends combining-mark attachment. Every attribute run must retain the original regular font.

The default CoreText constructor, 4096 UTF-16 limit, ordinary-space source windows, original line-end checks, native lookahead, resource/cancellation guards, and existing 76 controls are unchanged. In particular, maqaf can expose an original non-space line-end refusal. That guard is preserved; successful admission alone is not evidence of a corrected export.

The original PinkhaPDFHebrewPunctuationTests.swift is carried byte-for-byte from Git blob c3940220106f4a4fc15d0c631b9a2dfd99bf58dc (50,196 bytes, SHA256 d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21). No existing test or expected value was changed.

## Independent reference fixture

PinkhaPDFHebrewPunctuationReferenceTests.swift adds three narrowly scoped methods:

1. Explicit, separate preimage capture of complete original paragraphs.
2. Comparison of the actual nativeParagraphPages output with that frozen whole-paragraph reference.
3. Nine additional negative controls for the newly recognized punctuation branch.

Five corpora reuse the original 200-repetition c394 inputs with their exact source hashes. Five boundary variants add only a short original Hebrew/ordinary-space prefix so the relevant punctuation is exactly at UTF-16 offset 4096. Each of these ten corpora uses the original body geometry 487.28 x 721.89 and table inner geometry 231.64 x 709. Two extra geometries for the maqaf boundary corpus come from an actual short original CTFrame wrap transition. The complete compound's independently measured prefix width is bracketed first by 0.5 point, then, only if needed, by the fixed radii 1, 2 and 4 points (at most eight short native frames). The lower line must end in [compoundStart, compoundEnd); the upper must include the complete compound and at most its following ordinary space. A break before the complete word is valid; a break specifically after maqaf is not assumed. If no native transition is observed, capture fails. Both selected first lines must also match the independent whole-long original first lines exactly before the reference is sealed.

The whole expected geometry comes from complete original CoreText paragraphs, using the existing long-body TEST-ONLY kCTTypesetterOptionAllowUnboundedLayout mechanism. The short maqaf probe supplies only independent widths and observations. Neither overlapping candidate windows nor candidate output supplies a whole-long expected result.

The original long-body helpers are preserved except for their private lb-to-hpr prefix. Glyph IDs, font names/sizes, run status, source indices, glyph positions/advances, text matrices, line metrics/bounds and native page ranges are compared exactly. Only translated line origins use the existing 0.000001-point tolerance. Actual original attributed substrings, window offsets, ordinary-space boundaries, contiguous drawn coverage and undrawn lookahead are checked explicitly. This fixture makes no whole-PDF painting claim.

The nine new negative controls are a combining mark immediately after each of the five punctuation scalars, a late bold run, a late underline run, a late strikethrough run, and the original 9.5-point/5-spacing footnote profile with maqaf. Each binds the reviewed candidate writer and observes the genuine default constructor: a natural success must remain on the whole path (bounded count zero); a natural nil must retain the original unsupported-block refusal. Only the actual expected error enum earns refusal credit. Cancellation, I/O error, any other error or an unexpected normal return fails without refusal credit. No forced nil or weakened existing control is used.

## Required separate native phases

No Native allocation, compiler execution, test execution, reference capture or candidate comparison has occurred for this candidate.

Phase A requires a separately coordinated, source-bound native build of the preimage writer SHA256 b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1, the unchanged c394 document fixture, and the frozen reference fixture. Select only testCaptureImmutableOriginalWholeHebrewPunctuationReference with PINKHA_CAPTURE_HEBREW_PUNCTUATION_REFERENCE=20261213 and a new PINKHA_AUTHORING_ARTIFACTS directory. The capture verifies source bindings, uses create-only outputs, reads back all bytes, writes a SHA256 sidecar and marks both files read-only. An existing target is refused.

The actual original default-typesetter result is recorded for every corpus; a default nil is never forced. Only a wholly unselected capture or comparison phase uses the original explicit-opt-in XCTSkip/NOT_RUN convention. A supplied wrong selector, partial comparison parameters, conflicting phase selectors or any failure after explicit selection is a failure.

Phase B requires a new, separately coordinated source-bound native build of the reviewed writer candidate and the identical reference fixture. It must explicitly select PINKHA_COMPARE_HEBREW_PUNCTUATION_REFERENCE=20261213 and receive the already frozen PINKHA_PUNCTUATION_REFERENCE_PATH and PINKHA_PUNCTUATION_REFERENCE_SHA256 plus a new artifact directory. The comparison cannot generate or modify the reference. Missing/invalid input, a source/hash mismatch, any genuine native refusal, any line mismatch, or absent real bounded coverage fails qualification. Each of the ten corpora must actually exercise the default-nil bounded path. All 22 geometries are attempted after successful input validation; real failures are retained. The output report is also create-only and read back.

Source-file hashing is an additional guard; the native owner must independently bind the compiled executable and preserve original build/custody gates. No current Ori Core22 workspace or 360-file stage may be altered before a distinct phase handoff. Existing 40-case document tests and 76 controls retain their separate acceptance role.

## Finite size forecast and remaining gates

The source namespace measured 517,774 bytes before this note. Source preparation remains inside its 64 MiB new-disk / 256 MiB RSS allocation.

The native reference has ten inputs shorter than 15,100 UTF-16 units and exactly 22 geometries (318,844 input UTF-16 units in aggregate across geometries). The original cap is 32 pages per geometry, at most 704 pages. Each frozen reference/comparison file has a hard 64 MiB cap; two files therefore require at most 128 MiB plus source, sidecars and logs. A conservative planning allowance is 144 MiB of new test evidence and 2 GiB test-process RSS, separate from compiler/cache/runner forecasts. This is a forecast, not an allocation or a measurement; the original native resource owner must grant a finite live capacity window before either phase. No budget is reduced to fit current free space.

Independent source review by עידו is complete for the admission delta and the reference fixture. Its three source findings (phase selection, actual maqaf wrap coverage, and truthful refusal/source binding) were corrected in one delta; the eight reviewed hunks reproduce the final reference source byte-for-byte. This is SOURCE_CLEAR only. Compiler, reference capture, native comparison, original document replay and existing-control qualification are all NOT_RUN. Source clarity and branch publication do not imply runtime PASS. No merge to the integration or release branch, signing, deployment, UI-regression edit, copy/color correction, or foreign workspace change is authorized by this source handoff.

## Primary references

- Original implementation: Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift at e148df2.
- Original oracle mechanism/helpers: PinkhaPDFLongBodyParagraphTests.swift, blob 243ef17d8396ec5014ace8fade43c56bba0a9cf1, SHA256 e86d7dda096d62bd16d38d8bbf139409515720e3434f58d0e6114a2296abe211.
- Unicode strong RTL classification: https://www.unicode.org/Public/18.0.0/ucd/extracted/DerivedBidiClass.txt
- Bidi does not establish line-break/shaping equivalence: https://www.unicode.org/reports/tr9/tr9-52.html (section 3.5.1).
- TEST-ONLY CoreText reference option: https://developer.apple.com/documentation/coretext/kcttypesetteroptionallowunboundedlayout

The Apple runtime's Unicode/font behavior is measured by the separate original reference; it is not inferred from a newer Unicode data version.
