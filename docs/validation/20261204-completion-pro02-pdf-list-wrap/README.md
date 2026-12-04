# Native PDF wrapped-list content columns

The original editor places its marker beside a text view. In the prior PDF, only the first source line followed the generated marker; wrapped lines and later paragraphs returned to the marker margin. The defect affected bullet, numbered and checkbox blocks, including actual footnote roots.

## Change

The PDF writer measures the existing prefix with its original CoreText font and applies a logical leading indent to continuation lines. Later original paragraphs receive the same first-line indent. A footnote root measures both its note-number prefix and the existing list marker. The marker text, first source-word position, source UTF-16 ranges, inline spans and original note descendants are retained.

The original 6,472-byte glyph/tag/link/strike renderer is byte-identical. The bounded complete-paragraph typesetter and its refusal guard remain unchanged. Snapshot/model/native mapper/DOCX files are outside this leaf.

The original UIKit contract is in [TextBlockContentView.swift at the base commit](https://github.com/davidpovarsky/anytype-swift/blob/a113823ccd176e5fae77bfae64a0db950ccae818/Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockContentView.swift): the text view begins after the separate leading view. Apple's [headIndent](https://developer.apple.com/documentation/coretext/ctparagraphstylespecifier/headindent) and [firstLineHeadIndent](https://developer.apple.com/documentation/coretext/ctparagraphstylespecifier/firstlineheadindent) define the corresponding logical leading distances.

## Native qualification

One new method ran in the original export-component package, with explicit Xcode 27.2 / Swift 6.4.2 and one build job. It reads the generated files through original PDFKit, including [selectionsByLine](https://developer.apple.com/documentation/pdfkit/pdfselection/selectionsbyline()).

| Source | New methods | Assertion failures | Actual PDFs | Stable inputs |
| --- | ---: | ---: | ---: | ---: |
| Baseline writer 7d1adfe6 | 1 | 180 expected, 0 unexpected | 12 | 89 |
| Candidate writer b2e349a5 | 1 | 0 | 12 | 89 |

The exact same new test bytes, SHA256 53ec7a2c, ran in both rounds. Only the PDF writer changed. Previously accepted suites were not replayed.

The matrix covers three list styles, LTR/RTL, modern/legacy tags, actual body and anchored note roots, natural wrapping and a source paragraph break. All 24 first-word coordinates are unchanged. The largest candidate leading-edge deviation is 0.0245 points. The method also checks full original Unicode/niqqud in ActualText, structure resolution, inline links, reciprocal footnote destinations, source spans and page bounds. Explicit marker-text exclusion assertions cover bullet and checkbox symbols; the numbered prefix is not separately excluded by a textual assertion.

Both the worker and the root independently inspected the saved numbered RTL/LTR candidate page 1. The observed content columns align, including the footnote prefix; source paragraph breaks and niqqud remain visible, with no observed clipping on those two pages. This is a bounded visual observation.

## Exact custody

[ACCEPTANCE.json](ACCEPTANCE.json) records the complete hashes, native times, changed inputs, test scope and limits. The private closed packet is 876,206 bytes, SHA256 c849e3fa4b1183946edb66845cab9b32531e5607f6bc613532432faaebd36930. All 143 members, including 89 source inputs and 24 actual PDFs, were independently read back on Mac and Google Cloud. The tested product/test files also match the canonical branch bytes.

The initial no-launch resource refusal and original red result are preserved. Transient transfer failures were inspected before controlled continuation. This object has not yet been submitted to the encrypted cold archive; its quota gate is separate from the verified two-host source/evidence custody.

## Remaining gates

The mixed Hebrew/Latin/numeric PDFKit continuation-copy failure and valid 12,430-unit single-paragraph CoreText refusal remain open. The prior heading/bookmark experiment remains unaccepted. This change does not qualify manual paragraph-alignment modes, whole-App behavior, iPhone/iPad or physical-device acceptance. The broad writing/export stage stays open.
