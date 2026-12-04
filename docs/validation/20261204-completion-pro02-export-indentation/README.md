# Native indentation export

**Scoped native result: three retained model methods passed, and two PDF methods passed in a separate candidate run.** The original App fixtures have only passed a syntax check. The valid long single-paragraph limit and the existing PDFKit mixed-copy gate remain open.

The implementation uses Anytype's original layout to carry both content ancestor level and actual leading inset into the transient export snapshot. This preserves quote and callout spacing, metadata boundaries and complete authorized closed-toggle content. The original unique-ID, reachability, repeated-node and depth guards remain in place.

The PDF renderer uses the actual inset in the original CoreText frame, with direction-aware leading placement. Footnotes start a new relative layout context, while their descendants retain native spacing. The original drawing, annotation and strikethrough section remains byte-identical to the source base. All product bytes remain the same as the initial source checkpoint.

[NATIVE_QUALIFICATION.json](NATIVE_QUALIFICATION.json) records the six exact final source postimages and all receipt hashes. [SOURCE_SCOPE.json](SOURCE_SCOPE.json) is the retained earlier NOT_RUN checkpoint, published in `09c8728f5da3ce08ffcb4c0d488fdad3a9010390`; its original test fixture was subsequently corrected as described below.

## Actual native runs

All runs used an isolated copy of the original component graph, Xcode 27.2 / Swift 6.4.2, one build job and separate caches. All 89 inputs remained stable within each run.

| Run | Actual selection and outcome | Interpretation |
| --- | --- | --- |
| Original baseline | Three model methods passed. Two PDF methods produced 17 assertions, including one unexpected refusal. | Flat indentation was reproduced; one valid long source paragraph was refused by the original typesetter. |
| Corrected baseline | The same three model methods also ran unchanged. The two PDF methods produced 21 expected assertions and zero unexpected failures. | The corrected source paragraphs exercise indentation and note pagination. |
| Candidate | Only the two PDF methods ran; both passed with zero failures. | The sole input change from the corrected baseline was the PDF writer, from `3d63b411` to `7d1adfe6`. |

The three model passes are carried separately from the original baseline. There is no combined five-method green result.

Four real body PDFs cover Hebrew and Latin leading geometry in modern and legacy tagging paths. Native PDFKit checks verify nested numbered blocks, the outer sequence's return to its original position, the original 48-point quote ancestry, nested checkbox marks and the original linked word. Two real three-page footnote PDFs verify relative offsets of 0, 20, 40 and 0 points, continued content, reciprocal note destinations, original source data and valid structure/ActualText. A native inset that consumes the entire text width is explicitly refused.

The exact source test used by both corrected PDF runs is `18d3a50babf00853eeeb9c229379b4e604d215156a64fbcc8435664ce633a761`. The final raw native log is `400e33b23d128c785e201c3ee393cea1678804df80c0fa0c41c8feda21b32130`. Existing accepted exporter suites and earlier mixed-copy/outline experiments were not selected.

## Valid long-paragraph limitation remains open

The initial source fixture contains one valid Hebrew paragraph with niqqud: 12,430 UTF-16 code units and Unicode scalars, or 12,431 units including the exported paragraph terminator. The original `CTTypesetterCreateWithAttributedStringAndOptions(paragraph, nil)` returns nil, and the original guard reports:

`CoreText could not safely lay out the complete native paragraph at UTF-16 offset 12.`

This is an unresolved production limitation for valid content. The exact original source and failure log `6091ea41` remain retained. Issue [1221175029626881](https://app.asana.com/0/0/1221175029626881) tracks it independently.

For the indentation and pagination test, the same 200 source units were placed into four complete source paragraphs of 50 units each. No work limit was disabled, original paragraph context was not split by the renderer, and no assertion was removed. The resulting three-page acceptance does not establish support for the refused single paragraph.

## Source custody and remaining acceptance

The compact source and raw-receipt packet is 198,749 bytes with 59 regular members, SHA256 `72f86ffce26b8e0ae51dab2cfed180d30d29927b7234c84ca1dce9dd4a720ed3`. Every member and all six canonical source postimages were read back on the native host and the development server.

The separate closed native packet includes all 89 component inputs, 16 real PDFs and all retained rounds: 1,462,690 bytes, 157 regular members, SHA256 `2a2c20655b61573214cd2b9a954b1bd75915b96003aa01e69e475925ef122d97`. Its additional complete transfer and cold archive are still pending at this checkpoint. Private artifacts and logs have not been published in this repository.

Coordinated intake requires the separately owned DOCX candidate `a9252263` with this exact model/PDF source. Native App projection fixtures, mounted iPhone/iPad behavior, mixed-copy correctness, bookmark navigation, full SDK/App acceptance and release remain governed by their existing gates.
