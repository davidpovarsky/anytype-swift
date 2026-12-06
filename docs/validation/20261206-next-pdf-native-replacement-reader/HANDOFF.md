# Existing native ActualText: actual extraction handoff

## Result

Original installed PDFKit read the two exact retained R4 PDFs once at **11:58:58 UTC on 6 December 2026**. Compile and read exited 0. This means the observation completed; it is not an exact-copy pass.

| Observation | Original before PDF | Completed after PDF |
|---|---|---|
| Document/page/attributed/whole-selection string | `BEFORE é AFTER` | `BEFORE é AFTER` |
| Extracted cluster | U+00E9 | U+00E9 |
| Extracted UTF16 length | 14 | 14 |
| Source cluster | U+0065 U+0301 | U+0065 U+0301 |
| Source UTF16 length | 15 | 15 |
| Exact source UTF8 | false | false |
| Literal source/NFD matches | none | none |
| Literal separately named NFC comparison | range {7,1} | range {7,1} |

Actual full extracted UTF8 is `4245464f524520c3a9204146544552`. Every native string and each original logical-unit selection is retained with raw bytes, scalars, requested/returned ranges and geometry. No normalization was performed. Before/after page and document strings are byte-equal.

The prior native fixture's successful before/after equality therefore did **not** establish exact NFD copy. Its original nested ActualText source and drawing/byte preservation tests remain valid in their original scope. This new observation does not distinguish whether local ActualText was ignored or a later native extraction behavior composed the output. It provides no basis to accept a semantic-stream extension as a fix.

## Inputs and unchanged contracts

- Original R4 source: `12d81b69c5e3a220274699e75c5aab3f5801d00f`.
- Original NFD fixture file SHA-256 `4a9b506e20c815e5d1051f3e67a767e30ff95c9e83c32dcd03be9b5bfa730759`; current file remains byte-identical.
- Before PDF: 8,087 bytes, SHA-256 `4bdf2cc0a6bd6c57437d658da0d5ad56406309b579fe161cbeb7ff2999ae1a06`.
- After PDF: 8,611 bytes, SHA-256 `637bcbefb002c4110d68f919ab3e2ab6e6fe1f01eb2cd9cd47d80d5ca1516d7f`.
- Both match their original sealed packet `35646960561e28cdfa400088426622a8374f515acfa4a73eb463f2ce653ec4ca`.
- Reader source: `c446d9457f32a0fc211ec989552b75251ea5cd6c`; independent root and peer source reviews CLEAR.
- Original writer, legacy helper, strict fixtures, font/CMap/drawing streams and dictionary-only completion entrypoints were not changed. No new PDF was generated.

## Actual native and custody

The exact original installed Mac1 toolchain was Xcode.app 27.0 / Swift 6.4. The original PDFs were generated in historical R4 on Mac2's 27.2 toolchain; this reader's version is recorded separately. No claim is made that they are the same reader/runtime version.

Compile took 4.453201 seconds; the read took 0.365244 seconds. Exact wait4 maximum RSS was 398,950,400 bytes for compilation and 23,085,056 for reading, within the 512 MiB own ceiling. Finite 120/60-second bounds, all current memory aliases, live foreign leases, OS margin and exact own process-group closure were preserved. No process-count cap or global limit change was used.

All **11 input files and five installed headers** were stable. Captured compile/read PIDs and groups independently returned ESRCH; the managed lease finished exit 0 and all three own locks were free. Native budget is released.

Immutable packet:

`/Users/m1/builds/pinkha-next-pdf-native-replacement-255b921a/delivery/pinkha-native-replacement-reader-20261206.tar.gz`

- 280,121 bytes; SHA-256 `c8246b30e91a5f68bdebb41744f62cfec4073464d6e90696cf75a1f406d138ff`.
- 49 regular / 48 indexed members, all read back.
- Manifest `pinkha-native-replacement-reader-20261206/manifest.json`; SHA-256 `cacb8cda4a035770e0ee7c99fed9341367ae8873c59b1a38b56243d5068ba6ea`.
- Raw native JSON: 98,790 bytes, SHA-256 `aece8c9826dcce01342bf298898732c4d3896efd9c4f4ea5b7ee49a4871e639f`.
- Native log: `628862ac535bdbabb467e92573c650eb90bf8afa807b77a1c48305b5a2213f9e`; original four PDFKit diagnostic lines are retained.
- Independent reconciliation: `37b66b06ed67597035692d6823e9ba791e0dab19b0eca9842ff72853fd9093f2`.
- Actual result: `82beb9742a2b6f18d30faccdf468a197547e61508b20ac154890ebb74bc0be80`.
- Includes the exact executable, all source/header inputs, both PDFs, original fixture source, raw selection records, resource samples, logs, source-copy custody and lease/closure proof.

The original exact-copy/scalar-order gates stay **OPEN**. The earlier 804 original-copy assertion failures remain unchanged. No production semantic stream change is implemented or qualified.
