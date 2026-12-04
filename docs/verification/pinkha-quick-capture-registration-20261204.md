# Quick Capture published-idea registration recovery

## Qualified source and boundary

Source commit: `d940861de3a81c5c6f3ccf48bbf25e5a149bf705`

Branch: `codex/pinkha-pro02-quick-registration-20261204`

Base: `4ceba26ce9e085e014ba40b70538516cac779229`

A native Quick Capture publication can succeed before the parent document's existing ideas-list metadata accepts the new object's reference. Previously, a failed registration left only the current sheet pointing to that published object, while another capture or pending-row selection could replace it. There was no explicit registration-only retry.

The View now uses `PinkhaQuickIdeaRegistration`, a transient production state holding the original published object and Space IDs. It records pending, registering, registered and retry states. Retry invokes only the existing idempotent `PinkhaPendingIdeas.remember`; it never invokes the native publisher or creates another object. A concurrent call cannot dispatch another write or report an in-flight write as acknowledged.

The sheet preserves the published reference when registration fails or is cancelled. Another capture and pending-row replacement remain unavailable until registration is acknowledged or an explicit original link/archive operation has completed. The original document remains available for opening. Once the active operation has settled, an explicit Close action can confirm leaving this route; this does not delete or roll back the published object. Active work disables dismissal. Successful registration and a later list-refresh failure are reported separately.

The original native bridge and `PinkhaPendingIdeas` implementation before the View are byte-identical to the base. Their SHA256 is `5fcaff62c02fa8ba917b7270fb7cf9b7b6b492253dbf2b3a658c9f7b8a20ee07`. Original coordinator, publication service, owner factory, permissions, Space checks, durable metadata schema and native draft storage are unchanged.

## Actual native qualification

On 2026-12-04 at 15:40:25 UTC, the original full PinkhaKit package at the exact published source was compiled and five new methods in `PinkhaQuickIdeaRegistrationTests` executed on the Apple toolchain. The test runner used one job and the worker's own cache. The existing TorahInspectorKit dependency remained at `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, with a clean checkout.

Result: **5 methods passed, 0 failures**; selected-test duration 0.003 seconds and build duration 58.40 seconds. All 177 recorded input files were unchanged after execution. No previous accepted methods were selected for another run.

| New production-state behavior exercised | Result |
| --- | --- |
| Failed registration retains the exact published ID bytes; explicit retry uses the same identities | PASS |
| Concurrent registration dispatches once and does not acknowledge pending work; an acknowledged registration is idempotent | PASS |
| Cancellation failure preserves the published reference and permits an explicit retry | PASS |
| Cancellation before dispatch never invokes the registration operation | PASS |
| An actual acknowledgement received after dispatch remains accepted despite surrounding task cancellation | PASS |

These controlled asynchronous callbacks exercise the actual production state used by the View. They are not substitute native owners, publishers, metadata stores or SDKs. The App View separately passed native Swift syntax parsing. The View's connection to the original store, synchronous busy latch, retry action, replacement guards and acknowledgement/refresh split were source-reviewed.

## Exact source hashes

| Repository path | SHA256 |
| --- | --- |
| Anytype/Sources/Pinkha/Authoring/QuickCapture/PinkhaQuickIdeaCapture.swift | `2bd8b4adc73ff77afab119869624ac1a2e1198ba7e00dbbba797f5fe07c70df1` |
| Modules/PinkhaKit/Sources/PinkhaKit/Authoring/QuickCapture/PinkhaQuickIdeaRegistration.swift | `63b3d41029ce27080f68198e96ebbe26619835abadb4de18c203698423e4dadd` |
| Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaQuickIdeaRegistrationTests.swift | `4f44b976cb6d41313a9ffb8f9601658bba3eccaa3a481f76dc7c5b9c4c49fd51` |

## Private evidence receipts

Raw logs and host-specific records are kept outside this public repository. The closed evidence bundle was read back on the Apple runner and copied to the development server with member hashes verified.

| Evidence | SHA256 |
| --- | --- |
| Full input manifest | `7628406989c8749baa923bdfc7206dd4439cc3e7e7c2d2c5f0576703fa6e5cb4` |
| Native execution receipt | `3126551ca22fd82ef90ed2158aae5435ce9df05c76c0455492e05012a7159b82` |
| Native test log | `e01c0aca9c4afdd98522103b26c3d40f9894fa0fbda7921e07073e27ee91a51b` |
| Source-binding receipt | `3e43f04cbc67f78929b76711a49a9b569ce9ffdff6e581cb7865cd60d3addd30` |
| Five-member evidence bundle (12,761 bytes) | `465338af93ab98e2d1a7086dadd4c440c521a70bb3ce88e5d3c9ac7307882d1e` |

App typechecking, mounted iPhone/iPad UI, actual publication/metadata/permission behavior, offline capture, relaunch, Share Extension and the original created-object owner integration remain separate open acceptance gates. These component results do not close IDEA08 or certify the full product.
