# Native DOCX ordered-list continuity — 2026-12-04

## Change

Original block ordinals now share one editable DOCX numbering instance while they are consecutive in the same story. A non-numbered paragraph, explicit restart, ordinal gap, or new footnote starts a new instance. Body and footnote lists retain their supplied visible numbers. The writer guards the Int maximum before incrementing. This changes only the existing native DOCX writer and adds original-adapter regression tests.

Source base: `7c95fa7529cf96f3da058034408670030aa60b24`.
Writer SHA256: `901c722eeee6d28c7c49f502da12e805993fe4685e743f6e3d6efe504287d1c9`.
Test SHA256: `c7bac182f9e1c999fc5e32ae4f5b4e1fc7a38ea5916f31a12342db5c33c52099`.

## Native qualification

Xcode 27.2 / Swift 6.4.2, macOS arm64, serialized original PinkhaKit exporter component graph with original TorahInspectorCore, ZIPFoundation, and native document exporter adapter. No substitute exporter or Services stub was used.

The graph contains 87 measured inputs. Thirty-two production files bind to the intake source; the two PDF legacy components bind to the separately qualified `3e3697a5abcba65f5c5568ddfb86d5866ff85866` handoff. The original native adapter SHA256 remains `1fccffb1bcbd7f7667868656168903b846591317b68174616ebbaf026f63b9b8`. This qualifies the exporter component and the exact changed files, not a complete current App build.

An initial baseline build failed before executing tests because a current PDF writer and handed-off legacy PDF tests were not the same qualified pair. That failure and the explicit graph correction are retained. No assertion was removed. Restoring the exact previously qualified PDF pair allowed the unchanged DOCX regression suite to run.

| Run | UTC | Outcome | Raw log SHA256 |
| --- | --- | --- | --- |
| baseline-r1 | 14:14:55–14:15:41 | Compile failure before tests | `7aa902ae8427cf213f9f53ccd9a41a6141d09283b3f0deec839de468366d0999` |
| baseline-r2 | 14:20:14–14:20:20 | 3 tests executed, 11 assertion failures | `f8d8d2ad3b1dd9809843453a59e824f782ae884f7fba1c6e89422f8ff5f54b10` |
| fixed-r1 | 14:23:51–14:23:56 | 3 tests passed, 0 failures | `011848aa5e9539c5c1792e9b2bfaafbfa2db22d1e647aaf25a04d2e2053465aa` |

Every input is unchanged during each accepted run. Between baseline-r2 and fixed-r1, only the DOCX writer differs. The tests exercise actual DOCX archive members through the unchanged native adapter:

- Consecutive ordinals 4, 5, 6 share one numbering instance, preserving Hebrew, niqqud, emoji, escaped text and RTL.
- Restarts, ordinary paragraphs, ordinal gaps and bullets split the intended sequences.
- Body numbering and two real footnotes retain independent sequences and exact footnote references.

The fixed native test binary witness is SHA256 `9bb92a3d2cb5c6b74782b2bb492cfe6a5285ceab9f3f9e85190a5418e57524a6`, UUID `9061EE0C-3B04-3BF3-8079-0F512F8AD376` (arm64). Its record is retained; the binary itself is not included in the closed evidence bundle.

## Artifact readback

All six baseline/fixed DOCX archives pass ZIP CRC checks with identical member names. List instances change 3→1, 9→5 and 6→3 respectively. Only numbering and paragraph numbering references change: removing those references leaves document and footnote XML identical. Abstract numbering, bullets, relationships, styles, settings and all other members remain byte-identical.

Readback receipt SHA256: `83a057da997558c2ab00f8b5cfa00c61d29b258dbc26ca4dde00be1b3f95ddf9`.

The private closed evidence bundle (331,162 bytes), including exact source, raw failures, successful run, manifests and generated archives, has SHA256 `1547a261fa2cf307041875bf1edb0ef459c66abb94b74b14e4a56ad1437e7257`. The existing encrypted Development Archive verified both upload and independent restore on 2026-12-04; private host paths and raw operational receipts remain outside this public repository.

## Acceptance boundary

This is native exporter component acceptance. Word visual layout and interactive list editing, full App compilation, original iPhone/iPad flows, SDK admission, and TestFlight are not claimed by this receipt. Those remain under their existing product acceptance owners.
