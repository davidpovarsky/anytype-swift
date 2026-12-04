# PDF legacy structure completion: exact-source intake

This continuation recovers the native-qualified implementation without replacing the earlier failed fixture with a passing claim.

## Source custody

Base: `5402503c9806d27212597aca3fde628b77be2f5c`.

| File | SHA-256 |
| --- | --- |
| `PinkhaPDFExport.swift` | `3902476082658d06530078a39972cf98b1948fb0e919c13c0c5ca0354022a5d4` |
| `PinkhaPDFLegacyStructure.swift` | `d459840d1936c883094120a732356a99ba68481bd052f873358da129d2fc6b6c` |
| `PinkhaPDFLegacyStructureTests.swift` | `a5c0fa94fb6296a24ca03b2a5ec737b588043c9082d47b9edce5b57e805136da` |

The test above uses the full original text's UTF-16 count for its semantic mark. The earlier failing fixture used a literal length of 5. Its original source and failed run remain retained separately. An older source copy also contains one extra trailing newline; this intake uses the exact native-qualified bytes.

On 2026-12-04, all 86 inputs in the original Writer round 2 manifest were read back and preserved with the original logs. The manifest is SHA-256 `a95b64df21a2100e6c31ffe6cf608c70bfd63f37c891d73a784f96c66862d663`. The 34 original PinkhaKit source inputs and existing export-test input were compared against this continuation: 34 are identical; only the unrelated research repository differs. The export snapshot, footnote projection, semantic text, formatter, Writer, helper and test bytes relevant to these PDF checks are unchanged.

## Implemented behavior

The original CoreText Writer retains its shaping, paragraph pagination, typography, semantic footnotes and rendering. Its completed output still passes the original native structure validator.

For the specific fresh classic-xref PDF dialect emitted by the legacy CoreGraphics tagging path, the helper builds the missing ParentTree from the actual structure elements and page marked-content IDs, sets each page's StructParents value, and removes the unresolved IDTree only after establishing that no element defines an ID. It rejects unexpected references, duplicate or mismatching content IDs, unsupported graph shapes and unsupported PDF formats.

The incremental update preserves all original drawing bytes, fonts and ActualText. The original file ID is retained, the changing ID is updated, and freed objects use a linked free list with correct generations. Existing valid modern output is returned byte-for-byte.

The internal legacy-tag option lets native tests exercise the real legacy closure on a newer platform. The public entry point keeps its normal platform/compiler selection.

## Reused native evidence

These are separate observed checks, not a combined passing suite. They ran on Xcode 27.2 / Swift 6.4.2 on macOS 27.

| Check | Observed outcome |
| --- | --- |
| Helper round 3: retained legacy completion and valid modern no-op | Two methods passed. The third method failed due to its fixture matching expression; that failure is retained. |
| Helper round 4: unknown/inconsistent graphs | The corrected negative method passed, covering 14 refusal cases. |
| Writer round 2: real legacy tags and semantic footnotes | One method passed; multipage output, exact source text/marks, resolved native structure, unchanged drawing pixels and the original uncompleted-output validator failure were verified. |

Writer round 2 raw log: SHA-256 `e82ba5c3ccfb2fb1fdb99b6b9cacb2f7e006e4968cc599cd32085168f7863a07`.

Helper round 4 raw log: SHA-256 `0364cd629fa3fcaf367da1e551baa0f7889ff9fddb2be51ec007fbd3a4359ac8`.

The native Writer and helper tests were not rerun merely because this source was recovered on a later global commit.

## Open acceptance

A true older Xcode 26.4.1 / Swift 6.3.1 build still needs qualification. Exercising the legacy closure on the current native platform does not establish older-toolchain acceptance.

PDFKit's mixed Hebrew/Latin/numeric extraction failure remains open. A distinct continuation probe added inline ActualText, ReversedChars, and both to an existing one-line failing PDF. All three retained the original rendered pixel hash `af5781388d165d15dc289763f7de236e3264009d3bd7218649bce77f9037985f` and the same incorrect identifier order. No product change was adopted from that failed hypothesis.

Full application, iPhone/iPad and release acceptance are not implied by these component results.
