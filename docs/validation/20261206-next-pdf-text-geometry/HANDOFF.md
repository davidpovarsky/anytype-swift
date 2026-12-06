# Original PDFKit text and geometry inspection — sealed handoff

This is a read-only inspection of four original, hash-bound R3 PDFs. It does not modify the original PDF writer, strict fixture, font data, glyph streams or any PDF bytes. The original strict method remains unchanged with its actual 12,188 failures; this inspection is evidence for reviewing the measurement premise, not a replacement product gate.

## Source and native outcome

- Executed public source: `c215580c832d7141dd7280fd126d80d8618e873f`.
- Base qualified cohort: `9fb318083eb38cafb2cb1801963109c995ac6811`.
- Mac1, installed Xcode 27.0 / original PDFKit and CoreGraphics; standalone Swift executable, no simulator and no full-package replay.
- Actual compile exit 0, 4.642695 seconds; kernel maximum RSS 403,636,224 bytes.
- Actual inspection exit 0, 2.423453 seconds; kernel maximum RSS 397,623,296 bytes.
- Original controller exit **125**, retained exactly. Sixteen genuine PDFKit stderr diagnostics preceded the one JSON summary, so the controller's single-line assertion failed after the native processes completed.
- Independent reconciliation verified the original raw log, artifact digest, all 11 original input/source bindings and five installed headers, captured process/group closure and all three owned locks. No native command was replayed.
- The later controller-only parser correction accepts exactly one schema-bound summary while retaining every other native log line. It has **not** been used for another native run.

## What the original APIs actually returned

All eight pages returned equal character counts across `numberOfCharacters`, NSString UTF16 length, Unicode scalar count and attributed-string UTF16 length. Both string APIs returned byte-identical text on those pages. These particular BMP inputs therefore do not support a count-length explanation for the mismatch.

The numeric character index and the logical extracted-string offset select different content in these actual PDFs. In the short original modern file, logical range `{119,8}` selects the pointed word at x=168.33335, y=107.815. `characterBounds(at:119)` is at x=418.194764 and rectangle selection returns a final nun; the bound's center maps back to native index 119. The whole raw index/range/rectangle/center records are retained so this conclusion does not depend on inferred index equivalence.

Using already-recorded `PDFSelection.bounds` for each logical single-unit range, each of the two long PDFs supplies 200 words × 8 UTF16 units × 4 rectangle components = **6,400 comparisons** against its original short control. None exceeds the unchanged 0.05-point threshold; the maximum difference is 0.000004999999973165359 point. This is a derived observation from native values, not a new rendering or strict-suite run. All source cluster boundaries, native indices and logical ranges remain separately recorded.

## Exact scalar-order copying remains rejected

The original source word has scalar sequence:

`1489,1456,1468,1512,1464,1499,1464,1492`

All 402 extracted occurrences instead have:

`1489,1468,1456,1512,1464,1499,1464,1492`

The sheva and dagesh are returned in a different order. Both page extraction and range selection preserve that actual difference; literal search finds zero source-exact occurrences. No Unicode normalization or changed expectation is used.

The original short modern and legacy font ToUnicode streams are byte-identical (SHA-256 `9182059195d5218d7e03af9150e56b2adf766009486d7c03fca3921e011c6395`). Code 35 maps to beth+dagesh, and a separate code 34 maps to sheva. This is concrete evidence of the emitted mapping, not permission to rewrite a font or substitute hidden text. The actual page content object 4 contains MCID tags but no stream-level ActualText in either mode. Raw source structure, compressed objects and decoded streams are retained.

## Immutable custody

Packet:

`/Users/m1/builds/pinkha-next-pdf-text-geometry-255b921a/delivery/pinkha-pdfkit-text-geometry-inspection-20261206.tar.gz`

- 2,306,409 bytes.
- SHA-256: `010d59e2399ed9d3572fb0bfe460931a99546cb417933552151d7e2ff51ed080`.
- 51 regular members, 50 independently hash-indexed members.
- Manifest member: `pinkha-pdfkit-text-geometry-inspection-20261206/manifest.json`.
- Manifest SHA-256: `c3cfd9f90c56c8cee38d1d47dfbab6267e203caeca53e87aa25a1004cd05bc76`.
- All members reread and verified at 2026-12-06 11:21:47 UTC.

The packet includes all four original PDFs, the actual executable, exact input CAS, full 30,750,297-byte native JSON, complete stderr/stdout, admission/resource/process receipts, original controller failure, independent reconciliation, derived comparison code and observations, raw CMaps/content streams and the previously retained inline ActualText probe source/receipt.

| Evidence | SHA-256 |
| --- | --- |
| Full native inspection JSON | `03f1af786b2ce4d28a1fc7f5a9afe05706d4632f76b8a6156333cafc95f78139` |
| Independent no-replay reconciliation | `5204039a2a5e4324df2fdaed83c700930b55849256a68e61277723ad27835783` |
| Derived logical-range comparisons | `d0c8ad73fcba9fe82258c785789226b7d49545b7f7ce9c6043a308cf6533428b` |
| Executed native binary | `75e38ef17e93363d2853189a144fdd6b85eb72245f6538802517d29a92ee55e1` |

## Acceptance boundaries and next work

The exact-byte copy failure remains open. The original strict geometry assertions have not been edited or rerun; any measurement correction requires separate review of the documented range API and these raw observations, retaining every unit and the original threshold. Full PDF color, complete product, App and reader gates remain open.

The next proposed work is a concrete original-writer/API scalar-order repair, after inspecting the existing native tagging and previously rejected probes. No duplicate ordering probe, normalization, alternate renderer, hidden text, font replacement or work-limit change is authorized by this handoff.

Conversation `conv-255b921ab603498188a57fe1ea49dfdb`; real agent `agent-ebb7b5e133444fe2b05edab1e3730b6d`. Root owns integration and cold-archive publication.
