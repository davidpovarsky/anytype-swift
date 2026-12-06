# Original pointed Hebrew paragraph: bounded native layout

## Outcome and limits

The original exporter now generates the complete 12,430-UTF16, 200-pointed-word footnote as three PDF pages in both original tagging modes. Its canonical footnote table is generated as nine pages in both modes, preserving both rows, header/data ownership, materialized-empty versus absent cells, all 200 words and the two reciprocal note links.

The complete 118-line, three-page CoreText record is byte-identical to the independent whole-paragraph oracle: `4934d5c0bad8d552370983a0f739219056730bd6b3bb045e9dcf48f9e3c4d5f4`. It binds glyph IDs, fonts, run status, source indices, positions, advances, metrics and absolute x/y origins. The corrected end-spacing gate additionally compares all 23 final-page line/run records and origins with a genuine original complete-paragraph control.

**Full PDF acceptance remains open.** The original strict PDFKit method actually produced 12,188 failed assertions on R3: 402 page-string UTF8 comparisons, 402 selection-string UTF8 comparisons and 11,384 per-character geometry comparisons. These assertions, tolerances and source bytes are unchanged. The qualified baseline already failed two short-control UTF8 comparisons before refusing the long paragraph. Long-paragraph geometry was not observable on that refusing baseline; its new failures are not relabeled as a baseline pass or an independently established platform defect.

No full App, SDK consumer, device, release, copy/color, Word or complete-project acceptance is claimed.

## Source

- Qualified intake: `e22d5471040920fb50530a0510b0aa37104555a7`.
- Original failing fixture: `2ea2422a4522e3960783eab70fe7b80922217716`.
- Implementation: `3e5e56b212c46e9396ac7b15b4dce8233ce6f463`, with the pre-native once-only rounding correction `6c75da12c2365d11515cfd1ef3fbbdf5600c4035` and genuine Swift `CGColor.typeID` correction `bef435113ec4a2f821207d2ce524f40dbd2e4809`.
- Latest tested source: `fa1038770dd05ee532fa698c23cf9daffae31857`.
- Writer SHA256: `93c00a6d55b80da34718667c40b398fa334c781622f3b63538a780e0a37f96bb`.
- Final seven-method fixture SHA256: `8132caf3351a63fe0b8a372e8869aae4a825c5cf7e825a9b1dd2175c85e7e2af`.
- Branch: `codex/chatgpt-wave15-next-pdf-bounded-paragraph-20261206`.

The final handoff leaf changes documentation only. Execution remains bound to each phase's exact source; there was no bookkeeping replay of all seven methods on the final leaf.

## Implementation

The original whole-paragraph CoreText constructor, with default effort policy, remains first. Only its actual refusal can select bounded contexts, and only for precisely admitted plain Hebrew footnotes: original regular Helvetica 9.5-point attributes, RTL/right alignment, original spacing, plain black, Hebrew letters and attached marks, ordinary spaces/full stops and the one original final newline. Mixed text, controls, unknown characters/attributes, changed font/style/link/color and unsafe boundaries retain the original whole-path behavior or refusal.

Each context contains at most 4,096 original UTF16 units and ends at an original ordinary space. An artificial final lookahead line is not drawn. The next context starts at the exact original source range and must continue the measured native baseline exactly. No replacement paragraphs, persisted IDs, normalization or substituted line-breaking characters are introduced.

Every frame carries its exact local attributed context and original source offset. CTLine/CTRun ranges therefore remain local to the text used for ActualText, links, strikes, destinations and drawing. Pagination, height planning, keep-with-next and table fragments use the original layout path. Real paragraph spacing is applied at the original end.

All production constructors retain default/nil options. No unbounded-layout option, forced embedding, alternate renderer, producer replacement or glyph-order workaround is used.

## Native phases

| Phase | Source | Actual outcome |
| --- | --- | --- |
| Baseline R1 | 2ea2422 | 1 method FAIL; 3 failures: 1 unexpected original CoreText refusal and 2 strict short-control UTF8 mismatches |
| Candidate R1 | d3746d7 | Compilation failed at obsolete Swift CGColorGetTypeID; 0 tests |
| Candidate R2 | bef4351 | Fixture compilation failed at ambiguous numeric types; 0 tests |
| Candidate R3 | f31b563 | 6 methods: 4 PASS, 2 FAIL; 12,190 failed assertions, 0 unexpected |
| Original control R4 | b44de72 | 1 independent original complete-tail control PASS |
| Corrected spacing R5 | fa10387 | 1 corrected spacing method PASS |

R3's four passing methods cover the immutable 118-line oracle, keep-with-next, the full canonical long-footnote table and 13 unproved-context negatives. R3 remains historically 4 PASS / 2 FAIL; it is not relabeled after the later fixture correction.

Every phase used the full original PinkhaKit package and exact TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. All 266 package inputs and 417 dependency inputs remained unchanged. Each runtime phase copied and verified all 38 regular members of its executed XCTest bundle. Compilation-only phases have no executed-binary claim.

Execution used the authorized Mac1, installed Xcode 27.0, jobs=1 and no simulator. Original baseline and successor controllers are retained. Successors honor the current host owner directive that process counts are observations only; actual memory/disk admission, source/cache ownership, finite deadlines, sampled owned-process RSS, wait4 and exact PID/group closure remain enforced. No OS limit or foreign process was changed.

R3's compiler-plus-XCTest phase took 38.491 seconds, with kernel maximum RSS 470,515,712 bytes and sampled owned-group peak 410,091,520 bytes. These are phase measurements, not isolated export-performance claims.

## Correcting the newly false spacing premise

R3 compared a 22-line final page with a separately rounded one-line control. That premise caused two failures: gap 16.5 versus 17 points, and height 1,496 versus 1,497 points.

R4 kept the product and all six existing methods unchanged. It independently used default whole CoreText constructors for original ranges [10,112, 2,319] and [12,328, 103], plus the same following paragraph. The exact prebounded ceil/max calculation and all original line/run/origin records were compared independently.

The real 22-line tail plus following paragraph has 23 lines, suggested heights [274,12], used heights [279,17], gap 16.5 and local height 296. The immutable oracle's 1,200-point advance to the final page gives 1,496. The one-line control has gap 17 and already-rounded suggested size 12; combining it with fractional advance 1,462.5 produces the rejected 1,497 premise.

R4 raw control is 990,146 bytes, SHA256 `e608ff3377e2ba5ceea0a6a8acb99e2dd49600473c1176bb576a81ab85374a4e`. The original prebounded function hash is `e0333ec5dafaa56df903c7813464c62c178098cdd96c2108cb5532d501a09f4c`, bound to original writer `01f678e1aa94baef7c09a1545bf7b8f81bf366311d45b76b3e789fe15acd368e`.

Only then did fa103 replace the newly false oracle with the actual complete final-page control and add exact comparisons of all 23 lines, origins and glyph records after source-index translation alone. Root and the research worker independently reviewed the evidence/diff. The original strict copy/geometry method and all other method/helper bodies are unchanged.

R5 passed with actual JSON SHA256 `9b07cfbb31fa21dda45a9430bd419792fc9507373511fd3a6dde5cdb799b09da`. Every earlier failure, expected value, PDF and source snapshot remains immutable.

## Custody and remaining work

The outer handoff includes all six original closed phase packets, their source/dependency/binary bindings, exact product/test/controller source, ownership audit, raw PDFs, admissions and verified process closure. Its manifest identifies every original inner packet without rewriting it. The public phase record gives exact paths, hashes, counts, methods and resource measurements.

The Asana task remains open. Strict PDFKit copying and character geometry, the separate color gate and full original App acceptance are unresolved. A narrowly proposed follow-up checks height-planning rounding against actual drawing at original indentation/table widths; it is not reported as a demonstrated defect or accepted behavior beyond the exact cases above.
