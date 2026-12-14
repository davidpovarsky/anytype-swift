# Original research Core62 — V5 current-source execution

## Actual result

On 14 December 2026, the original full PinkhaKit package at source `88b73927541ff939a1f451858ddc5cd2acc5cb53` executed 62 selected XCTest methods: **61 PASS, one unexpected failure**. The entire run is retained as failed.

| Original component | Methods | Result |
| --- | ---: | --- |
| R107 focused question working set | 32 | 32 PASS, zero failures |
| IDEA09 difference review | 16 | 15 PASS, one unexpected failure |
| Earlier source comparison differences | 7 | 7 PASS |
| Earlier text difference algorithm | 7 | 7 PASS |

The source and fixtures match their original feature commits: R107 `2211a26f172184d525bf0eb6855524bc57b23fa6`, IDEA09 `121c75731e5e57cfdbce9f8296dfff80665ffb46`. No selected method or product code was edited for this execution. The original provider receipt hashes remain enforced by the original tests.

## Original failure and contract diagnosis

`testNilAndEmptyOptionalPayloadsRemainDifferentWitnesses` removes `rawProviderPayload` from the JSON DTO and expects a nil property. In the actual pinned TorahInspectorKit contract, `TorahTextDocument.rawProviderPayload` is a required `String`, and the original decoder correctly throws `DecodingError.keyNotFound`. The error occurs in the fixture's patch helper before Review is called.

The product's full-document witness compares sorted original Codable payloads. An optional metadata witness can be tested with an actual optional field such as `hebrewSectionRef`; this does not justify changing the required DTO contract or claiming that the original fixture passed. Its original source and failed result are retained unchanged.

## Source, runtime and closure

Actual entry: 2026-12-14T18:11:30.242754+00:00; return: 2026-12-14T18:11:34.330615+00:00. Independent closure: 2026-12-14T18:15:38.114369+00:00. PID/PG 83435 was absent, with no remaining own build/test jobs. All 366 package files were unchanged, TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` was clean, and the actual full-package test executable was byte-identical before, after and at closure.

The warm full-package `swift test --skip-build` run used its original exact source and private cache. Fresh RAM/pressure/disk admission and the exact command are in the retained phase receipt. No App or simulator run was entered.

Retained packet: `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/research-original62-20261214.tar.gz`, 27965 bytes, SHA-256 `bb3b28ff02c5d6025ed53826b7b65f0558d2d2f2a92d1b684d4c89eceb0d0687`. Raw log: 21887 bytes, SHA-256 `fc83886f679db54580414e13e60c44d411f296f641162f6ab77c1b88b314b168`.

R107 App37, IDEA09 App16, mounted UI, device and whole-product acceptance remain open. R129 selectors were not run. The R107 component pass does not convert the combined Core62 failure into a pass.

Identity: Yael, agent `agent-815a0495058944948aa54f0b4aeba93a`, parent conversation `conv-56df3cb99b3b4f8796b9573fc70be6d5`.
