# Original DOCX mixed-direction run fidelity

The original exporter applied w:rtl to a whole run whenever it contained Hebrew, including strongly left-to-right characters. The OOXML run-property contract excludes that combination. This change checks the existing Foundation ICU Bidi_Class=L property and omits only that override for a mixed run. Pure Hebrew, weak/neutral text and all non-Hebrew behavior retain their prior decisions.

No text is split, normalized or reordered. The exporter retains the original UTF-16 marks, links, RGB values, fonts and complex-script trait variants, language, paragraph direction, table geometry, real footnotes, canonical citation payloads and package parts. Original capture and PDFKit are outside this change.

## Source and fixtures

The normal isolated continuation starts at 9dea70bb8afa866e74859393967340e16698bf53. The fixture-only baseline and product candidate contain identical fixtures. One writer block changes; five exact expectation edits affect two of the existing ten property-ordering methods and their helper. Every original input/case/value and assertion count is retained; the other eight methods are byte-exact. The original Callout golden and frozen DOCX20 source remain unchanged.

Nine new genuine PinkhaDOCXExport.parts tests cover seven strong-LTR scripts/forms in both paragraph directions and both text positions; preserved Hebrew/niqqud/weak/neutral behavior; original rich-code fonts and RGB; UTF-16/link/color boundaries including a supplementary scalar; real footnote offsets/content; title/table/Callout provenance; bidi controls/CRLF/tabs; complete canonical citation payloads; and 512 complete mixed paragraphs with equality of every unchanged nontext package part. The XML reader is the original fixture mechanism, not a replacement writer.

## Evidence boundary

This is source preparation. Swift compilation, Native tests, Word rendering, original App capture, PDF, device and TestFlight acceptance are NOT_RUN. No expected baseline outcome or performance improvement is asserted. The complete inverse, protected-original conservation and later fixed-Git readback permit independent review.

Task: https://app.asana.com/0/0/1221305882687071

Primary contracts:
- https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.righttolefttext?view=openxml-3.0.1
- https://developer.apple.com/documentation/foundation/nsstring/compareoptions/regularexpression
- https://unicode-org.github.io/icu/userguide/strings/properties.html

Current source allocation is 160 MiB disk / 256 MiB RAM, Native 0. The exact finite three-host ownership audit is closed; two identical historical dirty writers and all unknown/missing rows remain owned/unknown. Raw foreign registrations remain private.
