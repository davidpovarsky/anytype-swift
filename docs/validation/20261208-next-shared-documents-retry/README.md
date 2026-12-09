# Shared documents: retry the failed source

A failed source now has an explicit **Retry this source** action. It reruns that original authorized source read while retaining any successful result for the other source, including the complete original records, coverage and limitations. The full **Find shared documents** action still begins both reads again.

The retained result is from an earlier independent read. The bilingual UI says so. This feature does not turn two separate provider results into an atomic or exhaustive query. Opening a result still uses the unchanged original Workspace route to read both sides again and match the complete original target witness.

## Source and lifetime boundaries

Only the original SharedDocuments Core and View plus a new real-domain XCTest fixture change. The complete original projection, Input/capture comparison, record witness, full-read methods, open action, cancellation/retirement callbacks, Workspace, provider and RelatedLoadState remain intact. Discard additionally invalidates the new retry token.

A retry starts only for a failed terminal side of the same full input. Concurrent retries, old full-read completions, previous retry completions and callbacks after cancellation or a new full read cannot install results. Ordinary failure retains the other side only after the App's original complete-pair authorization succeeds again. Access failure or cancellation discards the whole pair.

## Meaningful fixture coverage

Ten new original-component XCTest methods cover both retry directions; complete records and duplicate/Unicode fields; independent coverage and limitations; empty successful snapshots; two sequential failures; exact capture UUID, generation, scope, edition and hidden payload changes; stale and duplicate callbacks; cancellation/access invalidation; malformed returned targets; and the original fresh-opening witness requirements. All eight existing tests are byte-identical.

The complete source inverse and protected-region proof are included. No compiler, Swift test, App typecheck, mounted UI, RTL, device or performance run was performed for this change. **All 18 component methods and App acceptance remain NOT_RUN.** The old eight-method acceptance is historical evidence for its unchanged original source only.

## Ownership and information classification

Current task 1221293779665760, IDEA06 parent 1219881052322677. Positive original story 1221198087948508 identifies the same Research owner. The original three-host exact-path observation completed as job_7c2e28f9b540 with all 2,322 recorded child groups and its retained GCP controller/transports closed; no scoped conflict was observed. Discovery limits and unknown owners remain protected, and remote reader self-absence is not separately asserted.

Only own source and safe source proofs are published. Complete ownership responses, foreign registry bodies and raw Asana/HB/inbox evidence remain private on GCP/Mac. No resource forecast, physical file, cache, archive or lease is released by this source delivery.
