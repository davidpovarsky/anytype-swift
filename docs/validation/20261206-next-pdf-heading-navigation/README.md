# Native PDF heading navigation — qualified component handoff

Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`

Agent: `agent-ebb7b5e133444fe2b05edab1e3730b6d`

Heartbeat run: `chat-63658821a11f4f64b8e22df46a7427eb`

Asana requirement: `1219882515725832`

Repository: `davidpovarsky/anytype-swift`

Branch: `codex/chatgpt-wave15-next-pdf-heading-navigation-20261206`

## Outcome and exact acceptance scope

The original PDF outline now navigates to the first actual shaped glyph line of its canonical heading. The implementation uses the original CoreGraphics destination, original CTLine and original PDF object bytes. It does not replace the renderer or introduce hidden text, duplicate annotations, synthetic destinations or an alternate PDF importer.

Production leaf: **eef6055d8071bf08cb3c00c5ced3412c21ad6ece**. Qualified source base: **54e41cf4aaa38d81a1c7d9899634e5a265ef66f6**.

Acceptance has two separately recorded runs:

- **R8: three actual methods passed** at 2026-12-06 04:37:56.967 UTC, source **d91e5b997a864a0877863b8dc4d82468d73b318c**. These are the unchanged original strict heading/PDFView method plus the two witness, full-fidelity and interaction methods.
- **R10: one new boundary method passed** at 04:46:53.007 UTC, source **eef6055d8071bf08cb3c00c5ced3412c21ad6ece**. It exercises eight real cases across modern and legacy output: normal heading, heading with preserved leading blank/space/tab lines, generated title with blank source heading excluded from the outline, and 80 leading newlines continuing to page 4.
- R9 first reproduced six failures with the new boundary method on unchanged R8 production. Both normal controls passed. R10's narrow fix changes only when a bookmark consumes its name: after a real glyph line is observed. Empty lines still draw, tag, advance Span ordinals and retain their original text.
- The R9 and R10 normal controls are equal in **every recorded JSON field**, including destination, page, selected line and full-fidelity signature. Both modern/legacy control signatures are `f110abc6ae10f2aab29ff8e812af57e47c9f1611eadd9ee1ce408622fa43e391`. Comparison SHA256: `5ac85bc9660dcdfb982596b37e2982a6336007adddcee242881bbd0e7c9b4506`.
- All eight R10 cases preserve the complete native Span ActualText UTF8 exactly. The continued-heading case reaches its real first glyph on page 4, Span ordinal 21; no blank source lines are removed.
- The original three R8 methods were not replayed merely for bookkeeping on eef. Their exact source bytes are unchanged; R10 directly qualifies the additional branch and verifies normal-output equivalence.

This is component acceptance on the installed **Mac1 Xcode 27.0 (27A266a), Swift 6.4, macOS SDK 27.0**, using full original PinkhaKit and clean exact TorahInspectorKit **fc4b0aca347e6ad9f9172231b3f06d0fba184fea**. Each native run uses the original package dependency graph, one build job, an isolated owned cache and no simulator. No Xcode 27.2 claim is made for this Mac1 cohort.

Separate strict RGB/color attribution, mixed80 whole-document logical-copy, the 12,430 UTF16 pointed-Hebrew paragraph, full App, physical devices, TestFlight and release gates remain open or under their original owners. The ASCII80 interaction fixture here does not replace the mixed80 logical-copy gate.

## Concrete defect and native evidence

The original CoreGraphics outline used `CGPDFContextSetOutline` rectangles, serialized as `/FitR`. The original strict fixture generated a complete four-page document with five hierarchical headings and continued notes, but PDFKit navigation failed ten shaped-line assertions across modern and legacy output.

An isolated native CFURL fragment experiment was genuinely executed first. PDFKit treated the fragment as a URL action and supplied no internal destination. That route was rejected; its independent closed packet is listed below. No later product source depends on that route.

A genuine original-writer prerequisite then proved that `CGContext.addDestination` retains original in-use `/XYZ` objects in the fresh PDF even when they are not referenced by the outline. The PDF has no serialized `/Names/Dests` lookup for these points. The completion therefore does not invent a name mapping: it binds a caller-captured point, page and original native Span to one unambiguous existing native XYZ object and makes the outline refer to that original object.

Two further concrete representation/geometry findings were required:

1. R5 measured six genuine raw outputs, 24 headings and 96 FitR edge values. CoreGraphics serializes those rectangle edges after a Float32 conversion. Comparing the original Double directly rejected 18 edges, up to 0.625 of a seven-significant-digit serialization unit. Comparing `Double(Float(edge))` placed all 96 within the original, unchanged `0.500001` unit bound; the maximum was 0.492187499787633. Only FitR provenance uses this conversion. The actual caller CGPoint and XYZ matching retain the original Double values and existing ambiguity guard.
2. R7 read the retained native PDFs without rendering substitutions and bound all 24 headings to PDFKit line/character geometry. Exactly ten failed hits lay left of the actual first glyph due to real font side bearings. R8 records the original already-drawn CTLine's `CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)`, translated by its actual draw origin. This changes only anchor metadata. CTLineDraw, glyphs, fonts, shaping, source text, ActualText and paragraph identity remain unchanged.

Primary API reference: [Apple CTLineGetBoundsWithOptions](https://developer.apple.com/documentation/coretext/ctlinegetboundswithoptions(_:_:)) and [useGlyphPathBounds](https://developer.apple.com/documentation/coretext/ctlineboundsoptions/useglyphpathbounds). The actual installed SDK `CTLine.h` is retained in evidence, SHA256 `416e11cafbf0437b982afe34897294de64d365cdd447cb9f3b69cce589030e83`.

A native XYZ zoom of zero means unspecified zoom. PDFKit exposes that as FLT_MAX in this environment. The unchanged original fixture did not contain a finite-positive zoom assertion; none is invented or relabeled. Its actual point and shaped-line assertions now pass.

## Implementation and preserved contracts

### Original writer

`Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift` captures an ephemeral witness while drawing the original document:

- Canonical heading name, source ID/index, exact title, level and source order.
- Actual page, per-page Span ordinal and full original ActualText.
- Finite bounds from the exact already-drawn CTLine's glyph paths and actual origin.
- Original native point passed to `addDestination`.
- First actual glyph line, including a heading that begins with many empty lines; every preceding empty Span remains in the output.
- Generated-title source identity remains distinct, and source headings containing only whitespace are excluded from the outline without deleting their document text.

The final witness must cover every expected outline heading exactly once. Source order determines the original nearest lower-level parent hierarchy. Footnote content is not promoted into headings.

### Strict metadata completion

`PinkhaPDFLegacyStructure.swift` accepts only this writer's witnessed fresh classic PDF:

- Exact raw SHA256, canonical source sequence, full heading coverage, byte-exact UTF8 names/titles/ActualText and original Span/page identity.
- Full native outline hierarchy/order and original FitR provenance.
- Exactly one matching, original, in-use XYZ reference on the expected page. Missing, duplicate and near-collision destinations are rejected, including unrelated footnote coordinates.
- Original legacy restrictions remain: no arbitrary incremental input, encryption, object streams or nonzero-generation escape. The modern path may explicitly admit omitted optional StructElem Type only after its full existing modern graph validation; legacy callers retain the original default.
- The original source/stream/font/image/ActualText bytes remain an exact prefix. One incremental append updates only metadata references and parent links; table and Figure handling remain disjoint.
- Exact UTF8 comparison rejects normalized aliases. No coordinates are derived from FitR, no destination is synthesized, and no numeric tolerance is expanded.

Default non-outline paths retain their existing behavior. No external SDK writer, producer, editor or source owner was duplicated.

## Frozen acceptance methods and negatives

R8, unchanged after source freeze:

1. `PinkhaPDFOutlineNavigationTests/testPDFOutlineNavigatesNativeHeadingsAfterContinuedFootnotes`
2. `PinkhaPDFOutlineWitnessTests/testNativeOutlineWitnessKeepsOriginalPayloadAndRejectsWrongMappings`
3. `PinkhaPDFOutlineWitnessTests/testOutlinePreservesImagesTableContinuationAndReciprocalNotes`

R10, unchanged between its R9 failing baseline and R10 candidate:

4. `PinkhaPDFOutlineLeadingLineTests/testHeadingTargetsFirstOriginalGlyphLineAfterPreservedEmptyLines`

The witness methods retain original-byte prefix, rendered pixels, extracted raw UTF8, character bounds, annotations, original outline hierarchy/point/line hits and source-preserving image/table/reciprocal-note behavior. Fixed-offset mutations cover missing, duplicate and near XYZ destinations, wrong page/ordinal/title/order, missing targets and wrong raw digest. Native drawing payloads are not rewritten to make those comparisons pass.

CoreGraphics warnings printed during the genuine mixed legacy raw-fidelity stage are retained verbatim. The warnings are not suppressed or reclassified as a full product release result.

## Complete recorded history

| Phase | Source | Actual result | Meaning |
| --- | --- | --- | --- |
| CFURL probe | e0d416 lineage | Native compile/run completed; fragment URL became PDFActionURL with nil destination | Rejected route, independent packet |
| R1 | 26610f10e3e67918db981e8825d6662284860adc | 1 strict method failed 10 assertions | Original FitR failure; native XYZ prerequisite proved |
| R2 | 6cc00157523889f5154e11c2926c9900865125d0 | 3 methods failed at optional modern StructElem Type guard | Genuine runtime failure retained |
| R3 | e7da8b7d8f7df248fd82a4ae7dbd7750664c24f4 | Operational NO_DISPATCH; ps timed out before compiler/lease/tests | Not a product failure |
| R4 | e7da8b7d8f7df248fd82a4ae7dbd7750664c24f4 | 3 methods failed FitR provenance guard | No navigation success or tolerance change |
| R5 | 96a198f19274bdcf7d298bd45dc0a37790009e4d | 1 diagnostic method passed; six raw PDFs / 96 edge measurements | Representation evidence only |
| R6 | 03bda30e58de2f42c5d5b50d158a63854f0330bd | 3 methods failed 10 shaped-line assertions | Other fidelity gates reached; overall FAIL retained |
| R7 | 15c654a59c7b3d33b0c768e8935fcf87248912ad | Read-only native geometry compile/run passed; 23 inputs stable | Side-bearing diagnosis only |
| R8 | d91e5b997a864a0877863b8dc4d82468d73b318c | 3/3 acceptance methods PASS | Original navigation and witness/fidelity interaction qualified |
| R9 | 2e780e1e9c60c2b458e5e79088f5218c1bcfb068 | New boundary method failed 6 assertions; two normal controls passed | Real leading-line regression reproduced |
| R10 | eef6055d8071bf08cb3c00c5ced3412c21ad6ece | New boundary method PASS, eight cases | Additional branch qualified; normal controls exactly equal |

No failure or operational refusal is omitted, relabeled or converted into a pass.

## Source and binary identities

| Artifact | SHA256 |
| --- | --- |
| Final writer | 8acb6928b6752d0d68229ef0de024219e4f4f18e3c76047b930540868ef6a84b |
| Final helper | ba33efc5b61977fbfd9bde9fc615a7d0e959cc4d39420de882a5892b5f19eb68 |
| Original strict navigation fixture | ecd9da458e6862628958616eefaeaa73c7f0662d2da582a77807a0c295347bff |
| Witness fixture | 810e5757c38766f321211d0b5971c3c55c1457270b2769b67fd51555d737bbd2 |
| Leading-line fixture | a5676365397a42600588b4ca0bb2caec19eaa97520d46808e9819f0436f19baf |
| Final acceptance runner | 34c2066728d4e99173141fc14bcbc9bb8529ac2ac2633dc27bff27340e709211 |
| R8 native log | be1823bc7a117589f19884a00898b4a370ef5f92e3cd02f77349eb92464ee42d |
| R8 10-file/10,654,776B product manifest | 3ed56c4ff3d5d59ea063e81cbb3fed4e88331d534830314102d9f9387d0f790b |
| R10 native log | 08b0f2934058e78bad252fe92d59c8b546b37c25d2b53bb2d741e67ceb127668 |
| R10 10-file/10,745,176B product manifest | 580beb65e6e22341695a08d188c5f2ee0819a253f4f7f156c01446eca7296fe2 |
| R5 precision JSON | bf87dd48ce1580322f4b9fa92b9dfeb318da015a5e425b81692f90c5af896622 |
| R5 exact representation analysis | 58b476c5971a2bedafb1d01642d47a3ff68404a723167b1eb3ec4efb425169c4 |
| R7 native heading geometry | dd6d82c6350c37acef41a534fc431d48144ca2a97078c1812c77d53be1a97b5f |
| R9 boundary results | 45a59de68e536eae604ef07744d1bb8c17d420a0e5ff27147e49f1ca3a4c16b4 |
| R10 boundary results | 4b4b43479e26547f069f2aeb15cf77add2a1b270a24987b243b2d230e6768ed3 |

Each original SwiftPM phase keeps every recorded pre-build input unchanged and adds only its generated component/Package.resolved. That file has the same SHA256 `991d6e4b01c6dd63559f74a13902056291d334bfd2a207f900df505d7dc3a58a` in all eight package phases and pins only the exact original Kit fc4 revision. The first archive verifier incorrectly required the entire before/after dictionaries to be identical and stopped before creating any archive; its failure is preserved. The corrected verifier accepts only this exact generated lockfile and still rejects every changed/missing pre-build input or other addition.

R8 preserved 256 unchanged build inputs and 930 source/dependency bindings. R10 preserved 258 unchanged build inputs and 934 source/dependency bindings. Full source maps and all prior binary products are in the closed packet, not only these summary hashes.

## Evidence custody and operational integrity

Mac1 evidence base:

`/Users/m1/builds/pinkha-next-pdf-outline-255b921a`

The closed packet includes all R1–R10 phase results, raw logs/PDFs, complete native product bundles, source/dependency CAS and binding manifests, exact controllers, admission/closure receipts, original operational failure, original SDK headers and full final owned-source diff. The packet manifest covers every regular file except itself. Verification reads every archived member, rejects unexpected or unsafe members and checks all source/dependency bindings and native product hashes.

Rebuildable module/download/native caches, temporary lock files, the live git object database and unrelated workspaces are excluded. No native product or source receipt is discarded. Each phase's copied xctest bundle was sealed before cache reuse.

The separate rejected CFURL packet is already retained by root and is referenced rather than uploaded twice:

`/Users/m1/builds/pinkha-next-pdf-outline-probe-255b921a/delivery/pdf-outline-native-url-20261206.tar.gz`

1,167,337 bytes; SHA256 **2d9b11f4cd2239d0896874670708da2e7681b2b56fc5822326cde04de4375b0e**; 26 regular / 25 indexed members. Root independently verified it and archived it with collection d200 on 2026-12-06 03:42:38 UTC.

Original process enumeration timeouts are retained. The approved count-only recovery uses installed-header-bound libproc with complete buffers, two samples and the conservative UID/RUID union, plus real kernel/global limits. It does not claim executable enumeration succeeded. Actual owner/cache locks, live lease identity, memory/disk/process forecasts and four-GiB OS disk margin remain mandatory. No permissions, host trust, process limits or foreign jobs were changed. Root and the other workers independently reviewed the reader.

For the final packet size/hash/member count and independently verified binding count, see the companion `packet-receipt.json`. Root owns cold archival and eventual intake; this branch makes no deployment or complete-project claim.
