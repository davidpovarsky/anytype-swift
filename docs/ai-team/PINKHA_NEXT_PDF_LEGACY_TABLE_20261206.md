# Original legacy PDF table hierarchy — bounded native qualification

Conversation: conv-255b921ab603498188a57fe1ea49dfdb. Real PDF agent: agent-ebb7b5e133444fe2b05edab1e3730b6d.
Task: https://app.asana.com/0/1219604672449660/1221181619099583

## Product result and boundaries

The original legacy Writer now preserves canonical Table → TR → TH/TD → Span ownership across physical page continuations, including a table inside a footnote while the body table is unfinished. Original text, shaped drawing, images, grid paint, annotations and source identities stay on their existing paths. The modern Writer path remains unchanged.

This is native component qualification of the explicitly owned table-structure feature. The strict original 80-paragraph logical-copy failure, mixed Hebrew/Latin/numeric PDFKit copy, strict text-color attribution, physical iPad/iPhone, VoiceOver/PDF-UA, full App, SDK and release gates remain open. No failed assertion is skipped, normalized or converted to an expected failure.

The exact starting source was qualified root 181718ef95be4217457f8857be32bacc5f0f9320, containing Writer d86e94fa and helper bbbf00f9. No rejected color ancestry was merged. Original SDK/editor/producer and DOCX ownership remains separate. The old legacy feasibility PDF b351 remains rejected because its tags crossed a page boundary unbalanced. All candidate PDFs here come from new balanced output of the original Writer.

## Implementation

For each physical table-row fragment, the genuine legacy CoreGraphics API emits balanced empty Table/TR/TH/TD scaffolds. Original line/image/grid drawing follows without being moved inside those scaffolds. An ephemeral Writer capture records canonical table/row/column/cell identities, full original layout text and UTF16 fragment ranges, header status, page number and the exact ordered Span/Figure events. SHA-256 seals this witness to the generated raw bytes.

The default complete(data) helper and its flat scanner remain unchanged. Only the separately witnessed path admits table scaffolds. It validates the complete raw and platform-parsed structural graph, parent references, unique node ownership, exact source progress, page/MCID/column ordering and per-cell ActualText. It refuses missing, extra, reordered, ambiguous or orphan nodes; wrong cell, column, row or header; repeated completed continuations; changed source text or file bytes; and unwitnessed tables.

The scanner admits only the planned balanced BDC/EMC sequence inside empty scaffolds. All standard painting, text, image, graphics-state, compatibility and inline-image operations are rejected there. Only proven-empty scaffold MCIDs receive null ParentTree slots. Every actual glyph/image Span/Figure retains exactly one parent mapping.

[PDF Association approved errata 14.7.5.4](https://pdf-issues.pdfa.org/32000-2-2020/clause14.html) permits null entries for unused MCIDs or content without a structural parent. The first genuine native table/row/cell objects are reused across continuations. Redundant empty scaffold objects become free xref entries only after every surviving reference is checked. No canonical source identity or PDF object number is minted. Empty structural cells omit K rather than emitting a nonconforming empty child array.

The existing incremental appender updates only the proven structural dictionaries, page parent keys, missing parent tree and trailer/xref metadata. Every original byte remains an exact prefix. Streams, fonts, glyphs, ActualText and annotation dictionaries are not rewritten.

### Exact Unicode provenance

A real native control established that Swift String equality could accept different combining-mark order or normalized identity aliases. Successor 6efe8623a702388731184e13e3ca34ba52b4e69f compares UTF8 code units for table/row lookup, column and cell-ID arrays, complete original text across fragments, reconstructed fragment text and native decoded ActualText/Alt.

Dictionary keys remain safe: the preexisting String Set uniqueness checks reject canonically equivalent duplicate originals/rows/columns; every incoming fragment must first match the canonical table/row/column/cell identities byte-for-byte before it enters an index. Canonical-equivalent but byte-different aliases cannot reach those dictionaries.

A materialized text cell whose persisted text is exactly empty is distinct from a nil cell. The unchanged attributed() function appends the original paragraph newline; appendTable therefore captures "\n" with range 0..<1 for the materialized empty cell, while a missing cell is nil with range 0..<0. The original R5 fixture already constructs that exact boundary and its actual graph contains [["", ""], ["\n", ""]], one real Span and eight proven-empty scaffold MCIDs. This boundary was reviewed without a redundant native replay.

## Actual native phases

All phases use the complete original PinkhaKit package, its unchanged manifest and exact clean TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea. Toolchain is the actually installed Mac1 Xcode 27.0 build 27A266a / Swift 6.4 / SDK 27.0, not historical Mac2 27.2. Execution is jobs1, no simulator, in this agent's private previously sealed cache. Fresh source/owner/process/memory/disk admission and postflight snapshots are retained.

| Phase | Exact source | Observed result | UTC end / native log SHA256 |
| --- | --- | --- | --- |
| R1 | 5c205717b507aa4ff36cd4f39bc8ebb8765e889f | ZERO tests; two new fixture compile errors; 249 stable inputs | 02:05:39 / 52d274f3e613687331ccac032981a63b2116e3927327b0193d5716b4d9824913 |
| R2 | a7c4359f1702fa2ab0b30beefb380efa1b9d06a5 | One real product method, 11 missing hierarchy failures; no content/geometry/image/note/source failures; 249 stable inputs | 02:12:24 / 243903882b94cd1d0c53120fff943547bac9b52681819c19ab0ea9a974d7acde |
| R3 | 4cf583c89ceb6ba5e22ab015e2fda7c18a8f568f | ZERO tests; actual legacy BeginTag binding requires nonoptional CFDictionary; 251 stable inputs | 02:16:38 / ef4968084cf50d8768325fd15a1d4928e2862ac1176dc54929e0052024d782d3 |
| R4 | e373e84ba7632164c5653914609ae1c138362439 | Product compiled; ZERO tests due one closing-brace typo in new fixture; 251 stable inputs | 02:18:36 / 86657a0c873216edbb4f37e50ebbb3251b4db0b966d6722cb21abba96de1af2f |
| R5 | 8c832dfbd81c2554e3a58bec4eb331d8fd19dc71 | Three native methods PASS; 251 stable inputs; both full original baseline fidelity signatures identical | 02:20:21 / 84c868a3fe763794b08871c911615aceafa1e014f8e7402b52b4ac45dee42862 |
| R6 | 05452d4726297fef020830f18a7baa94f9be3d0d | One new Unicode control on unchanged R5 production, six real wrong-acceptance failures; 251 stable inputs | 02:27:33 / b2325e8f884274d01aaa73d3db1cb540523dd23d4b1a6e727585b85767058ff5 |
| R7 | 6efe8623a702388731184e13e3ca34ba52b4e69f | Three new/updated native methods PASS; 252 stable inputs; exact fc4 clean | 02:34:15 / b5a3766ca2112ed369047e0804738eb9e0dfc7b1db972111a162bcbbe27ee40e |

R1/R3/R4 are compilation failures, not product test failures or passes. Their original sources/logs remain retained. R3 changed nil properties to an empty native CFDictionary; R4 fixed one fixture grammar token. No behavior assertion was relaxed. The failed R6 control remains distinct from the accepted R7 successor.

R5 methods:

- PinkhaPDFLegacyTableTests/testLegacyTablesOwnEveryOriginalCellAcrossPages
- PinkhaPDFLegacyTableWitnessTests/testBalancedNativeScaffoldRejectsPaintBeforeNullParentEntries
- PinkhaPDFLegacyTableWitnessTests/testWriterWitnessKeepsEveryOriginalByteAndRejectsIdentityCorruption

R7 methods:

- PinkhaPDFLegacyTableWitnessTests/testCanonicalUnicodeAliasesCannotReplaceExactWriterEvidence
- PinkhaPDFLegacyTableWitnessTests/testFootnoteTableContinuationRetainsEachCanonicalTable
- PinkhaPDFTableStructureTests/testModernNativeTableHierarchyPreservesSourceAndPaintAcrossPages

These are two separate source-bound three-method passes, not a claimed six-method replay on one source. The R5 Writer and main genuine fixture remain byte-identical at R7. The helper successor narrows provenance comparisons. Accepted methods were not replayed merely for bookkeeping.

## Fidelity and canonical structure

The main genuine product fixture SHA256 a4f6c8437175bacdba3d87c9d620ea197c45d4b57ec89516a5e912529409ccf6 stays identical from the real failing R2 baseline through R7.

R2 and R5 full fidelity JSONs compare byte-for-byte:

- Paged original: f7d1dfc6adc036ed85f4899175732172c408fc1316d2cb942108eb0e9ede9255.
- Empty/nil/materialized original: d3f6dc22b97065e4050e84d83c4c721f062e003e27ba274e76104a73b68d6baf.

These signatures include every page raster, PDFKit text, physical ActualText and all annotation bounds, URLs, destinations and selected text. The five-page R5 document has one canonical Table and two logical rows; the long row's real cell Spans occupy pages 2, 3 and 5 while its footnote occupies page 4. Twenty-four scaffold MCIDs are proven empty. The one-page empty fixture preserves nil versus materialized empty cells.

The original modern-hierarchy fixture's obsolete legacy-flat-zero expectation is replaced by the complete existing positive Table/TR/TH/TD/Span assertions in both modes. Its ParentTree proof now permits an unmapped MCID only when its complete scope has no paint/text/state operations; all real Spans must still map exactly once, and modern output still requires zero unused MCIDs. No old content/structure assertion is simply removed.

At R7, modern and legacy full fidelity signatures are byte-identical:

- Two-page original table: e748876546964ef48a925bb23569ea20401042f33f677451149383039b35c311.
- Empty original table: 6063d7f4bf0bbc54c87781f9909a7979876de4bf5a0ac71398ad7a1e339d3349.

The new six-page footnote interaction preserves two canonical Tables and three logical rows. Actual fragment order is body row page 1, note row pages 3–4, body continuation pages 5–6, then its footer row page 6. Every unique original marker occurs once within its cell, every cell ActualText matches exact UTF8, both reciprocal note annotations remain linked, and completed bytes keep the exact raw prefix with equal pixels and PDFKit text.

The six Unicode mutations cover same-UTF16-length combining-order changes in captured ActualText and full cell source, plus decomposed table, row, column and cell identities. All six were accepted by R5 and all six are rejected by R7.

## Exact source hashes

| File | SHA256 |
| --- | --- |
| PinkhaPDFExport.swift | 302b15d74eec7401f91909b342e0bd758f1f1c88387e597919bf29886479adac |
| PinkhaPDFLegacyStructure.swift | 8e3ef343eacdeb187318db2538f58d6cbf45264c91ae259cecf65b1f75db164c |
| PinkhaPDFLegacyTableTests.swift | a4f6c8437175bacdba3d87c9d620ea197c45d4b57ec89516a5e912529409ccf6 |
| PinkhaPDFLegacyTableWitnessTests.swift | 676a2b5637ccfda58011d5eb81f91897a667acdaf82f95dd05911d851ec8b09f |
| PinkhaPDFTableStructureTests.swift | a647ec76a4fb772931fda80b936bf2da239b9153ff759b71dca8904f720dad70 |
| Tools/pinkha-pdf-legacy-table-acceptance/run.py | 76e712a64fcf710a27f30954a09f5a47800927ff35c6b9d01e9c786a3fa65c75 |

Mechanical source evidence retains the unchanged default helper, flat scanner, original CTFrame glyph/annotation/strike body and grid drawing. The new path does not consume or modify any producer SDK or editor contract.

## Custody

Mac1 owner: /Users/m1/builds/pinkha-next-pdf-legacy-tables-255b921a.
Branch: codex/chatgpt-wave15-next-pdf-legacy-table-20261206.

Original phase source maps, dependency pins and full source bindings, raw/completed PDFs, full logs, toolchain/resource receipts, all failures, independent signature readbacks and native test bundles are retained. R2, R5 and R6 binary products were copied and independently hashed before cache reuse; R7 binary products are likewise frozen. Root owns encrypted archive upload and independent restore, so no duplicate upload is performed by this child. Private PDF/native evidence is excluded from Git. The packet hash is reported after actual sealing and readback; source publication alone is not an archive claim.
