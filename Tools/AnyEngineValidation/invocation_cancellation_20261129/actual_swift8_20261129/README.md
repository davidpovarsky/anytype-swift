# Actual Oracle Swift cancellation component result

**PASS: the exact production helper and all eight corrected regression controls.** Root’s original `job_277169a14465` completed in 6.91 seconds with exit 0 on the existing Oracle Swift 6.4.3 AArch64 toolchain. Version, compiler and runner groups all exited normally and were positively absent; no forced cleanup or signals were required.

The accepted source is commit `03a7e1b5d4183221b4ba55e17856097b4e7c1da8`: unchanged production helper `38360897fff22c11cc36efc91ae5eaf5279fe8fa` (3,606 bytes) and corrected fixture `5728a42e18e80d418443f2a04acca8ee7327e3c2` (19,730 bytes). Root rejoined both whole source bodies before and after execution. The 255,640-byte executable matched SHA256 `440d1990388217bc70b03c94381ff78a68ac35d086ff8d3ce7e67f9b3a7982a2` before and after the run.

## Retained original outcomes

| Attempt | Original result | Meaning |
| --- | --- | --- |
| 1 — `job_dcba15b3fbfb` | FAIL, 0.08 seconds, zero command groups | The new output root inherited setgid/group 1002. Only a fresh successor root received the descriptor-bound ownership correction. |
| 2 — `job_3ab10c9666cf` | FAIL, 14.67 seconds; compile passed; seven controls passed and admission control failed | The cooperative fixture blocked an executor thread while waiting for admission. The production helper was retained; the three test barriers were changed to suspend. |
| 3 — `job_277169a14465` | PASS, 6.91 seconds, all eight exact controls | The corrected two-source component completed with normal group closure, exact source/binary readbacks, closed descriptors and its unchanged small-component resource limits. |

Both failed originals remain failed. The source-only contracts and peer records retain their historical freeze-time statuses. This directory adds the actual observations and complete Root qualification; it does not rewrite them.

## Acceptance boundary

The eight controls cover pre-registration cancellation, the continuation/task registration gap, admitted cooperative cancellation, preserved success and original errors, and eight finite concurrent completion/cancellation races. They performed zero native RPCs and zero account reads or writes. Cancellation after operation admission remains cooperative.

This is exact helper component evidence. It does not establish native Account.Select/T2-L causality, full App or package acceptance, Apple/device behavior, cloud quota, or the separate Swift23/Native56/117 acceptance gates. The tool admission does not claim a complete Swift dynamic-library/SDK input closure. W3 integration and current source-map adoption remain separate.

## Custody and publication

All 51 supplied Root members are retained verbatim, together with the complete `ROOT-MANIFEST.json`. N independently fetched and joined every whole blob by length, SHA256 and Git blob identity. Only this new evidence prefix is added above `4e84f6c755c1fc40ba1aef2e4d66ef57fd70f522`; production, tests, generated code, old evidence, accounts and active maps are unchanged. No test or compiler was replayed for publication. The original executable remains in Root’s owned Oracle output, with its retained whole hashes.

Use `ROOT-QUALIFICATION.json`, the original attempt3 job/stdout/readback/runlog/primary, and `ACCEPTANCE-DELTA.json` for the current outcome. Complete publication inverses and the final branch readback are recorded in the publication receipt.
