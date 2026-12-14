# Native footnote indexing — V5, 2026-12-14

## Product change

A document containing many native footnotes repeatedly validated every native block ID and searched all native marks once per note. Commit `2ad1fbf3b7507ab6c6482e771fc2dcbbd8aa5858` prepares a transient lookup once within `PinkhaFootnoteProjection`. The lookup stores the original full native block positions and invokes the original resolver logic on those positions.

The public resolver signature, exact UTF-8 anchor equality/hash, ownership guards, ambiguity rules, fragment boundaries, reference numbering, and source text remain unchanged. Two separated marks within one block are still ambiguous. Unmarked gaps still break adjacency. Preparation is lazy so that the existing empty/nested-note priority remains intact. The index belongs to one immutable export projection; it introduces no database, CRDT mutation, user-data rewrite, or change to document permissions.

The public API retains its original validation/error order. Resolution of an anchor not requested for the lookup falls back to the original complete scan. The shared resolution implementation remains the source of fragment and ambiguity behavior.

## Source and meaningful validation

| Phase | Exact source | Result |
| --- | --- | --- |
| Fixture-only baseline | `eae2d702bbb71d12bfb75758055084b3508cea17` | 5 XCTest passed |
| Product candidate | `2ad1fbf3b7507ab6c6482e771fc2dcbbd8aa5858` | 24 XCTest and 10 original Swift Testing tests passed |

Both phases used the full original PinkhaKit Swift package on the new Mac1, with Xcode 27.0, two jobs and the private warm build/cache. TorahInspectorKit stayed clean at `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. All 366 package files were checked against manifests derived from actual Git archives before and after execution. There was no package reduction, engine substitute, rewritten native test, source guard removal, or synthetic repository identity.

The same new fixture ran before and after the product change:
`PinkhaFootnoteBatchResolutionTests.swift`,
SHA-256 `1ad43efa5db0595cbe9ea184200ea29391efc52e94c3823c66f2bc0da99f991c`.

It exercises 128/512/1024 actual notes in reverse physical body order; Hebrew and niqqud, English, emoji, and decomposed identifiers; exact numbering and source fragments; full native adjacency; separated marks; empty/nested/missing issue priority; public wrong-document/limit/identity error precedence; and complete DOCX parts. The functional baseline already passed, so the change is a measured performance improvement rather than a newly repaired functional failure.

Candidate regression coverage also includes the 5 exact-child identity tests, the 5 depth/ownership/cycle tests, 9 original export tests, and all 10 original semantic-anchor tests. Existing test bodies were preserved. The native log identifies each method; receipt.json lists the 34 method results.

Noam reviewed the two source deltas independently, including the original `snapshot.validated` ownership guards and UTF-8 anchor hashing. His source review found no semantic change; the native results are separate evidence.

## Same-input timing observations

These are medians of three projection-only samples in seconds, collected by the identical fixed fixture on the same Mac1.

| Notes | Baseline | Candidate |
| ---: | ---: | ---: |
| 128 | 0.038170934 | 0.004361033 |
| 512 | 0.757569909 | 0.018912077 |
| 1024 | 2.683613062 | 0.038635015 |

The full raw samples are in receipt.json. Other fleet work was present and the build was Debug. These observations do not set a portable latency gate and do not measure whole DOCX/PDF export, UI responsiveness, or Word/Pages interoperability. The performance benefit is removal of repeated full-document validation/scanning for this many-note workload; resolution of multiple marks within a matched block still uses the original logic.

All **10 DOCX package parts** for the 1,024-note fixture have exactly equal SHA-256 values across baseline and candidate, including `word/document.xml`, `word/footnotes.xml`, relationships and provenance. The part hashes are recorded separately from timing observations. The export did not change source IDs, text bytes or body ownership.

## Closed native phases

- Baseline: entered 2026-12-14 17:38:42 UTC; exited 17:39:22 UTC; independent closure 17:45:34 UTC.
- Candidate: entered 2026-12-14 17:47:15 UTC; exited 17:47:48 UTC; independent closure 17:49:34 UTC.
- Candidate preflight: 23,322,509,312 available bytes, pressure level 1, 827,660,378,112 free disk bytes. Conservative additional RAM forecast 4 GiB, new disk 2 GiB, two jobs; the unchanged minimum available-memory gate was 10 GiB.
- Baseline PID/PG 63930 and candidate PID/PG 70110 were independently absent. No build/test process using this workspace remained; future RAM/NEW allocation is zero. Source and dependency verification passed. Workspace/cache and original logs remain retained.

## Evidence and intake

Closed packet:
`/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/batch-footnote-index-20261214.tar.gz`
— **58,781 bytes**, SHA-256
`e8c901df32d52566133aa2a8d5227e2ead857eb620c9b555ced4be6aaf7309a4`.

The packet contains both phase logs and receipts, the controller, full package manifests, the unchanged fixture and the two exact candidate source files. Transfer/closure receipt:
`/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/batch-index-closure-transfer.json`.

Standalone baseline packet:
`batch-footnote-baseline-20261214.tar.gz`
— **26,228 bytes**, SHA-256
`8477a9b7122726122811504fe7eadf9aca6756a80faee6795a26f6b55fdd6e6e`.

The product and fixture are on `codex/chatgpt-wave15-v5-yael-export-20261214` for Shira's staged development intake. A source-bound focused run will follow the actual integration commit. Release, signing and TestFlight remain outside this change; the original PDF colors/copy acceptance issue remains open.

Reporting identity: Yael `agent-815a0495058944948aa54f0b4aeba93a`, parent `conv-56df3cb99b3b4f8796b9573fc70be6d5`.

## Actual staged integration acceptance

Shira integrated the published product with normal development merge `88b73927541ff939a1f451858ddc5cd2acc5cb53` on `codex/chatgpt-wave15-v5-shira-development-02-20261214`. The full 366-file package manifest derived from that exact merge is byte/mode-identical to the qualified candidate package.

A fresh original-package invocation on that merge entered at 2026-12-14 17:55:54 UTC and finished at 17:56:20 UTC: **24 XCTest + 10 Swift Testing passed**, no failures. All ten DOCX parts again match the baseline byte-for-byte. At 17:59:59 UTC independent observation confirmed PID/PG 73707 and all owned build/test activity absent, all 366 source files unchanged, and the clean original dependency at fc4b0aca. Future RAM/NEW allocation is zero.

Postmerge packet: `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/batch-footnote-postmerge-20261214.tar.gz` — **27,117 bytes**, SHA-256 `9284487fa483ebbea3f64044df5591d410d3103a71a6301d4cb25b00e3313346`. `postmerge-receipt.json` records the exact methods, part hashes, source identity and physical closure. The first background dispatch returned a tool Internal error without a job ID; direct Mac/GCP observations confirmed that it had not created phase state or an owned process. One foreground invocation then performed the qualified native run. No product test or assertion was changed to accommodate that tool error.
