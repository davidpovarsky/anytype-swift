# Original Home search lifetime — entry cancellation correction

Task1221277464199043; source owner agent-8af61d3d52e94198b2d2a0e250635bbb, run chat-f4487ab8e6b34c8dabbdda5d676e76ed.

Root's independent source review found that a task already cancelled before its first MainActor entry could assign a new currentSearchID and retire a still-valid same-query request, before the original debounce threw CancellationError. R2 adds the entry cancellation guard before capturing a query or allocating/claiming a request UUID. All existing post-debounce, successful-result and failure publication guards remain exact.

This is a source-review correction. No Swift or App test was executed for R1, and no observed runtime failure is claimed. The original R1 candidate8c378b14301fb4511338bb2d9382fd5e20393888 and docs f4a5eb63dc56179c5173fba51de8979a4d734908 remain unchanged on their own branch.

## Product and fixture

The isolated R2 baseline and candidate share the same complete13-method fixture in the original AnytypeTests target. The12 R1 test method bodies, all fixture helpers and existing real-SearchService controlled middle-service boundary remain byte-exact. The added case starts a genuine current request, creates and synchronously cancels a second same-query MainActor task before any yield, waits for that cancelled task to complete, then supplies the first request's real original SearchService response. It asserts that the valid result publishes and the service observed exactly one request.

The baseline is current shared83eac610282470663ef9ae493070ee4576f07d49 plus the13-method fixture. The candidate changes only the already-owned original HomepageSettingsPickerViewModel and adds own documentation. The original300ms debounce, cancellation semantics, filters/layouts, archive/deleted handling, homepage persistence/callbacks, service/SDK producers and App target are preserved. There is no singleton/account/global-cache reset, replacement service or alternative host.

## Source and ownership evidence

Fresh current Asana, shared83e, unchanged R1 ref, absent R2 ref, exact19 protected full inputs, zero other exact HB claims and zero matching GCP processes were checked at12:36UTC. Root explicitly continued ownership of the same two paths and required no new Mac audit for this correction. The complete previous three-host exact-path observation stays private and is referenced by SHA4737b7dd6a19bfb648e64ad2e9e621834279a7d37604a3a7974dbf1bc4441a07; all missing records remain unknown.

The whole-source inverse records all six original-to-candidate literal operations plus the exact one-operation R1-to-R2 source change and the one fixture insertion. It rechecks unchanged original functions/properties, all19 protected inputs and the complete R1 source/fixture/proof.

## Acceptance state

Source comparison only. Swift compilation, baseline/candidate App13 execution, mounted App, real network and physical devices are NOT_RUN. Current PDF resource role remains source160MiB disk/256MiB RAM, Native0/App0. Original App-owner admission is still required. Raw foreign ownership/lease records are never included in this public source proof.
