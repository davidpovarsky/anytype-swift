# Native replacement-text reader

This source-only tool reads exactly the two retained native NFD fixture PDFs from original round R4 (source `12d81b69c5e3a220274699e75c5aab3f5801d00f`, native 5 December 2026 21:26:05–21:26:22 UTC). It does not generate, draw, normalize or modify a PDF.

The existing `testNativeCombiningClusterKeepsItsExactDrawingAndReplacementText` proves nested native CoreText ActualText, unchanged original drawing bytes/pixels and before/after PDFKit extraction equality. That method does **not** prove that extraction exactly matches source `BEFORE e\u{301} AFTER`. This reader records the missing actual observation.

## Fixed immutable inputs

| Input | Bytes | SHA-256 |
|---|---:|---|
| native-combining-before.pdf | 8087 | 4bdf2cc0a6bd6c57437d658da0d5ad56406309b579fe161cbeb7ff2999ae1a06 |
| native-combining-after.pdf | 8611 | 637bcbefb002c4110d68f919ab3e2ab6e6fe1f01eb2cd9cd47d80d5ca1516d7f |

Original packet: `35646960561e28cdfa400088426622a8374f515acfa4a73eb463f2ce653ec4ca`, 754,954 bytes, 303 regular / 302 indexed. Both files were independently matched to its members. Owned diagnostic copies retain the exact bytes; originals remain untouched.

## Native observation

The original installed PDFKit reads document/page/attributed strings, whole logical selection and each logical UTF16 unit. Raw UTF8 bytes, UTF16 units, Unicode scalar arrays and cluster boundaries remain separate. Literal searches for source NFD and a separately named NFC comparison target are recorded without normalizing either. Nullable results are not replaced with empty strings. No exact-copy mismatch is converted to success: the output records actual booleans and product acceptance remains NOT_ASSERTED.

The controller retains the installed header/API contracts, a finite 120-second compile / 60-second read, a 512 MiB own disk and 512 MiB sampled owned-process resident ceiling, and live owner/lease/memory/disk checks. Host policy 5732 makes PID counts observations only. Source/helper/fixture hashes, owned process groups and all original bytes are checked before and after. The new tiny reader has its own source/cache; it does not rerun the unrelated four-PDF pointed-word inspector.

The existing original writer, dictionary-only ClassicPDF helper, strict test methods and native drawing/source contracts remain unchanged. Native status at publication: **NOT_RUN**. Any later feasibility or semantic metadata implementation needs a separate explicit source scope and actual results.


## Actual retained-input observation

Source `c446d9457f32a0fc211ec989552b75251ea5cd6c` compiled/read successfully at 11:58:58 UTC on 6 December 2026. Both original PDFs return U+00E9 instead of source U+0065 U+0301, in document/page/attributed/full-selection strings. Exact source copying is false; before/after equality is true. This is a negative exact-copy observation, not product acceptance. See [HANDOFF.md](HANDOFF.md) and [native-result.json](native-result.json) for immutable raw inputs, scalar arrays, source binding and closure.
