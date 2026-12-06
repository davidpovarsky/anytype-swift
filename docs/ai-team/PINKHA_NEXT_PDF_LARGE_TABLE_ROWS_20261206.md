# Original PDF table row continuations — implementation and native evidence

Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`
Agent: `agent-ebb7b5e133444fe2b05edab1e3730b6d`
[Execution task](https://app.asana.com/0/1219604672449660/1221196454382816)

## Outcome and scope

The original PDF writer now continues a native table row taller than a printable page. Six distinct candidate methods passed actual Apple native execution: four in R5 and two additional boundary/empty-cell methods in R8. The production writer did not change between those runs.

The strict original 80-paragraph logical-copy method remains **FAIL**. Its new logical-copy assertion is retained unchanged. No overall PDF copy/color, application, physical-device, TestFlight or project-completion claim is made.

The branch is `codex/chatgpt-wave15-next-pdf-large-table-rows-20261206`. It descends from qualified `5380ec83f4948eade265b09c421f93fd5c2f6f4a`, with only the separately qualified reference-index production delta and original077 fixture transplanted before this feature. No rejected color-writer ancestry is included.

| Source | Exact value |
| --- | --- |
| Row production commit | `faaa73202f9f4d48850d3912af4bdf06b393469e` |
| R5 native source | `64cbb64df33f5e87850171c5c09f0e34b425d359` |
| R8 native source | `34fb68d54e83ee57f5ff5aa175387667bdf2ea2e` |
| Unchanged production writer SHA-256 | `d86e94faef3f755763ef59131826dd75aa2ee247de9301d939b63aafdf840936` |
| Final six-method fixture SHA-256 | `fe7af13ff96418c29ecad7a62d7bdd5f4210ccfef487ded495a4ce5e2635579c` |
| Strict original80 fixture SHA-256, still red | `418baf32efe3feaa1e09dcb6dce5799e628484955924d2084942183fed8efd5c` |
| Original dependency | TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, clean |

## Implementation

Only oversized rows acquire internal layout carriers. Every carrier shares the original complete cell `ParagraphLayout` and CoreText paragraph typesetter. The source paragraph is never divided into replacement document blocks; UTF-16 ranges strictly advance, and failure to advance remains an explicit error.

The original table and row IDs are retained. Modern tagged PDF keeps one original logical TR and its original TH/TD nodes across physical pages. The original flat legacy tagging path remains unchanged; this does not claim a new legacy table hierarchy.

A note reference belongs only to the fragment containing its original shaped marker offset. Its original note and return link are not duplicated. The final fragment can release unused vertical space to the next original row.

A row that fits a fresh page returns the original layout object. Both ordinary fitting rows and materialized-empty versus nil-cell controls preserve their complete native output signatures. No glyph ordering, color handling, original legacy parser, image rendering, persisted model, source mapper, SDK or editor was changed.

The original CoreText work limit remains enabled.

## Actual native phases

All test executions used the full original PinkhaKit package, its original manifest/dependency graph, exact clean Kitfc4, private source/cache and explicit installed Mac1 Xcode27.0 / Swift6.4. The wrapper stages only the selected original test files; it does not replace the product module graph. Jobs were1, with no simulator.

| Phase | Native source | Actual outcome | UTC end |
| --- | --- | --- | --- |
| R1, original large body/note rows and initial fitting fixture | `5236d636` |3 failures:2 original oversized-row refusals and1 new-fixture column/block ID collision. Preserved. |00:17:51 |
| R2, corrected original fitting control only | `f79841ea` |1 PASS. Only fixture metadata IDs changed; original validator and assertions retained. |00:21:12 |
| R4, one complete RTL paragraph on original writer | `a2fe5728` |1 FAIL: original row refusal, not a CoreText work-limit failure. Preserved. |00:26:10 |
| R5, candidate body/note/RTL/fitting cases | `64cbb64d` |4 PASS,0 failures. |00:27:20 |
| R6, original80 positive pagination and strict logical copy | `8feb2317` |1 method FAIL with2 assertions at the first logical-copy search. Original modern fitting/deferred-note checks completed first. Legacy branch was not reached. |00:32:20 |
| R7c, original materialized-empty/nil control only | `4e220f25` |1 PASS. |01:00:20 |
| R8, candidate exact boundary and empty/nil controls only | `34fb68d5` |2 PASS,0 failures. Prior4 methods were not replayed. |01:03:14 |

Every native phase retained unchanged source inputs and clean exact dependency pins. R6 mapped242 inputs; the other phases mapped241. Complete frozen input/dependency/test-bundle manifests were read back: **4,684 records verified** across seven executed phases.

R3, R7 and R7b are retained preflight **NO_DISPATCH** receipts, not test failures or successes. R3 did not fit memory. R7 retained obsolete historical disk reservations; the current lease audit showed they were no longer live on Mac1. R7b caught a stale disk expression in the controller update. The corrected current-reservation gate admitted R7c; no lease, foreign process, permission or resource limit was changed.

## What the passing fixtures establish

The long body row preserves90 left and65 right source paragraphs, pointed Hebrew, emoji and decomposed Unicode, original header/footer rows, sparse columns, formatting, an external source link and two reciprocal notes. Both tag paths produce6 pages. Modern structure has one Table, two original TR nodes, three TH and three TD nodes.

The long actual note-table row preserves110 left and55 right paragraphs and its original reciprocal return link. Both tag paths produce4 pages; modern structure has one Table, one original TR and three TD nodes.

The single RTL cell paragraph retains180 distinct source tokens inside one complete original paragraph. Complete tagged UTF-8, niqqud, emoji and decomposed Unicode survive3 pages, with original identity and its reciprocal note. No paragraph splitting or forced bidi override is used.

The boundary test first observes the real continuation page through PDFKit, then captures the genuine preceding source through its final newline. The marker starts the observed continued paragraph, at the preceding fragment's exclusive end. It has exactly one note and two reciprocal links, on the correct pages, for modern and legacy output.

The empty-cell test distinguishes original materialized empty blocks from absent native cells. It retains the original IDs, children, nil matrix positions and complete page/text/raster/structure/link output. The four earlier method bodies remain byte-identical; their per-method hashes are in the closed evidence.

## Complete fitting-output equality

Each signature covers all raster RGBA bytes, the full PDFKit text, page count, native structure/parent indices/ActualText, and complete annotation geometry/destinations. Raw PDF creation metadata is not used as a deterministic equality claim.

| Control | Modern SHA-256 | Legacy SHA-256 |
| --- | --- | --- |
| Ordinary fitting row, R2 = R5 | `3697e888d87bf9f7bd6dcfc0d81d0e461cfdd4ed06de3b162914036faf9c79da` | `e00eedb276b9b09b75845d0c15ea6844cf67d340432d638e14b8d662c1146892` |
| Materialized empty and nil cells, R7c = R8 | `30155360f0eb6514e0ba389ffccb680aba941c7b4b7c93bfe85ddff6ca8e94d6` | `20ecf1fed0b02184878da59aed930346d54cf811cf62fcf6778e87c2a3d08942` |

The paired modern/legacy rasters also match for the long body, long note-table and single RTL-paragraph fixtures.

## Preserved strict copy failure

The original80 fixture now requires complete positive pagination instead of the obsolete explicit oversized-row refusal. The narrow approved replacement adds full paragraph/niqqud uniqueness, selected bounds, ordered finite pages and original identity checks; the original earlier fitting/deferred-note and ParentTree/MCID assertions are unchanged.

Actual R6 produces the oversized modern PDF but fails its strict logical phrase lookup. Native PDFKit returns `מָקוֹר 0 Original bounded paragraph` instead of the original logical phrase order. The source phrase is retained in ActualText. The read-only diagnostic records all80 English phrase selections and all80 pointed Hebrew selections, while exact logical queries remain absent.

The test assertion was not changed to match reordered text, skipped, marked expected-failure or removed. This phase is not a PASS, and assertions after its first throwing selection failure are not claimed as executed. The broader copy and color gates remain open.

| Evidence | SHA-256 |
| --- | --- |
| R5 native log | `4d57639124208620de3645059c2c59bba4bafed51c04651ad2a988e03ae60310` |
| R6 native log | `efd685a338005b9f17842fa44ad2101a26ff4cd25ffcbf250b2d7eed79179c0c` |
| R6 oversized original PDF | `631ce8f3d2dddba0592c7192e4c7407d75dc6cff9f690743acf87021f2811246` |
| R6 public-PDFKit diagnostic stdout | `165ab05b334c604f0e0a3f69b6f302d5fbb0a512d8e888d2b3d65fe4f1e1a372` |
| R7c native log | `36100b2f61718224a054b0d50d1d2be4dae287f9e7fd598cdca77f87ddba0c04` |
| R8 native log | `59e0a76fa341bc4324e7022fa53c26eda37e10e2ce58bf6488df793be8a06ab4` |

## Custody and handoff

The owned workspace is `/Users/m1/builds/pinkha-next-pdf-rows-255b921a`. Each listed native phase retains original logs, source/dependency hashes, its actual test bundle and generated PDFs/signatures. Source inputs and binaries were frozen before private-cache reuse. All earlier failures and the current strict original80 failure remain available.

The closed packet is `delivery/pdf-large-table-rows-20261206.tar.gz`; its external receipt records the final archive SHA-256, member index and independent full member readback. Root owns encrypted archive upload and integration, so this handoff does not assert an upload before its acknowledgement.

Original upstream develop was observed as `7f4faf14b1d14274564a182c223d408527ce028f`. All edited writer/test/runner/report files are downstream owned. Original producer, SDK, editor and storage ownership is unchanged.

Next separately owned product requirement: task1221175029626881, the legitimate12,430 UTF-16 pointed-Hebrew paragraph rejected by the default bounded CoreText constructor. No unbounded-layout option or mixed-text override is included in this table change.
