# Exact caller versions for native document trash and restore

Status: **SOURCE_REVIEWED / NATIVE_PENDING**. The original four-case baseline is complete and physically closed. The product candidate has not been run or accepted. Shira approved normal development intake with that explicit status, followed by one combined original 24-case test on the final integrated source.

## Product defect and narrow change

The public fallback delete and restore methods first read the native snapshot, compare its native version with the caller's expected version, and prepare the original native operation from that snapshot. Swift String equality accepts canonical Unicode equivalence. Consequently, a byte-distinct version could pass the public precondition; preparation then carried the freshly read version instead of the caller's distinct opaque token. The original native CAS did not repair that lost public precondition.

Candidate 023c4d962375bb8caa95d17088a8f3d039af7c98 changes exactly two guards to compare their UTF-8 views. Exact-byte callers retain the original native mutation and acknowledgement flow. A mismatched token conflicts before dispatch. The explicit lifecycle-provider route, scope and backend validation, read/prepare/apply, history and acknowledgement handling are unchanged. No normalization, migration, schema or permission change is introduced.

The fixture commit is 5db390b6bc86e7026f6d995cd81482281ad72277, based on 5109660b2831033c1bea427135b46f3ea34a1a3e. Its four public cases use the original SDKFixtureBackend and SDKFixtureState. Only a fixture-actor version setter is added; the backend still records original sends and performs native CAS. Each mismatch case requires conflict, no new send/write and preserved native data. Restore first trashes through the original prepare/apply path and measures the subsequent delta without resetting counters. Exact controls require one native mutation, original preconditions and stable identity/metadata.

## Actual original baseline

Mac1 entered at 2026-12-14 21:49:24.989139 UTC and returned at 21:49:45.547519 UTC. Exactly four XCTest cases executed: the two exact-token controls passed; both canonical-equivalent but byte-different preconditions failed, with nine assertions showing that mutations were dispatched. The aggregate exit was 1, not a PASS. The raw log, selected-case results and complete process census are retained.

The original private SwiftPM package used one job, the three unchanged dependency pins and a finite 300-second/2-GiB owned-RSS limit. Peak observed owned RSS was 801,849,344 bytes. All 867 input files and the exact Package.resolved remained unchanged.

Independent physical return at 21:54:05 UTC verified controller 48500, Swift 48519, all 36 recorded process identities and source compiler groups absent in two observations. The workspace lock was acquired exclusively. Source and clean dependency revisions were rechecked and the baseline test bundle was copied and byte-verified. Future native RAM/NEW returned to 0/0. The later archive operation also verified that the independent observer had exited.

The original baseline source and test bundle, controls, source manifest and raw evidence are in the 16,028,413-byte packet identified by BASELINE-ARCHIVE-RECEIPT.json. Its 895 records were verified after transport to GCP. SHA-256: cd05b6e9525193d410edd04f2f34a0ce3b03f9ea239697af566c14c62c1aec18. No historical failure or prior product was overwritten.

## Intake and next native acceptance

Gilad read the complete method context and verified that reversing the two comparisons restores the entire original ManagedDocumentsAdapter byte-for-byte. This is a source review, not native acceptance.

The next native acceptance is one original combined run on the final Shira development SHA: the existing Host 9 plus SDK Rich 3 and outbox CAS 7; these four lifecycle cases; and the unchanged original testMetadataCASAndNativeTrashRestorePreserveLogicalID control. All 24 exact identities, the public API compilation witness, both complete per-package dependency maps, binary retention and original independent physical closure remain mandatory.

The separate candidate-five plan was not executed; it is replaced by this combined current-source run to avoid repeating the same cases. The baseline remains source-bound to 510966 with fixture 5db. Earlier integrated 19-case PASS belongs to source 54f64; later Sidebar inputs make that evidence inapplicable to the newer full graph until the new run passes.

No native allocation or standing reservation is held for this prepared acceptance. It will enter only after the actual coordinated capacity gate. The fixture is a producer component test: it does not establish full three-consumer UI, device persistence, release, ACL or soak acceptance.
