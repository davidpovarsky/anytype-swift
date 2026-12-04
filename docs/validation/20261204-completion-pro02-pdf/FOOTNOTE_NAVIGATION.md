# Native PDF footnote navigation

## User-visible behavior

Footnote superscripts now link to their note, and each note number links back to its source marker. A note that begins after continued footnote paragraphs resolves to its actual later page. Destinations and link rectangles use public CoreGraphics APIs and the original CoreText glyph positions.

Number annotations cover the shaped number, including its superscript baseline. They do not use logical caret endpoints across bidirectional boundaries. A note number no longer inherits an external URL from the first word of its note.

The original document text, semantic marks, layout, fonts, drawing streams and pagination remain the source of the exported document.

## Reproduced baseline

The original Writer produced no internal navigation annotations in the new two-page fixture. It also produced three copies of the first note word's external link, because its numeric prefix inherited that URL.

The baseline method failed on 2026-12-04 at 13:56:06 UTC, with the original Writer SHA-256 `3902476082658d06530078a39972cf98b1948fb0e919c13c0c5ca0354022a5d4`.

Baseline log SHA-256: `94f80b899486f49734d17945232923d1f15adacf473060f9a71326387a843c3a`.

## Native acceptance

`PinkhaAuthoringExportTests/testPDFFootnoteLinksResolveAcrossContinuedPagesWithoutChangingSource` passed at 13:58:49 UTC using Xcode 27.2, Swift 6.4.2 and the existing original component graph.

The same method renders both the modern public tagging path and the actual legacy tagging closure. For each two-page PDF it verifies:

- The original structure validator accepts the generated PDF.
- CoreGraphics resolves all four internal destination arrays.
- PDFKit resolves those destinations to the correct pages and coordinates.
- Every destination has exactly one reciprocal visible marker, and the note number returns to the original source marker.
- PDFKit hit-tests the actual number rectangles and selects the expected visible numbers.
- The second note begins on a later continuation page and its forward link reaches that page.
- Only the source word retains its one external URL.
- The original source text and semantic marks remain unchanged.

All 86 component inputs were unchanged during the accepted run. Its raw log is SHA-256 `d4cdbd916931979d23b8d546ea0cfd45da681d7958297cef4250d5d64f0ca727`.

Accepted source:

| File | SHA-256 |
| --- | --- |
| `PinkhaPDFExport.swift` | `e37bcc53c5b0d646bea92f4c2cc429b3b7f3940c7b22ed9672b5804097cb0f57` |
| `PinkhaAuthoringExportTests.swift` | `ddad22244c469b03bb266e3a75e07ae2992e49fb94cd258d94c04a56d6b495cb` |
| Unchanged legacy helper | `d459840d1936c883094120a732356a99ba68481bd052f873358da129d2fc6b6c` |

The initial fixture compilation errors remain retained. A subsequent observation failure is also retained: CoreGraphics resolves its named destinations into indirect destination arrays, so the native reader was corrected to inspect those actual arrays rather than require a name string. The acceptance still requires exactly four reciprocal links and exact visible-number placement.

## Drawing and text preservation

A separate native readback rendered both pages at 2x and compared the original baseline PDF, the modern result and the legacy result. Every rendered page has identical RGBA bytes across all three documents.

| Page | Pixel SHA-256 |
| --- | --- |
| 1 | `c106ee581dcead5d70f35a37e3dd925492ace22bf46d45cff87b015d92aa94be` |
| 2 | `f6e8bea0c1dcf975f5e41599056df4f9b776830b47d52a36969ef3bdfc3be884` |

PDFKit's complete extracted UTF-8 text is also identical: SHA-256 `5e370e8855ebf539df1277764ee683cd6ac31150a0f3284a6f4eda8cdb30c475`.

Readback record SHA-256: `b61bd5c44a95948a721a7ec4b621e14943b0c7ca371f70e57fd2240611c72bb7`.

## Remaining gates

This change does not resolve the separately reproduced mixed Hebrew/Latin/numeric copying failure in PDFKit. That original regression remains unchanged and open. Older-toolchain, full application, iPhone/iPad and release gates remain separate from this native component result.
