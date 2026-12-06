# Additional native consumer callback fence — source only

Task 1221198142985321; parent f806bf7640a9a3df29e8e4ac4a19cb9d8db12fd7. This successor adds six test-only methods. It does not change the original helper, its callers, the preceding seven cancellation methods, the nine preservation methods, or the component manifest.

## Qualification correction

The recorded baseline seven methods actually produced 3 PASS / 4 FAIL, and the product candidate actually produced 16 PASS / 0 FAIL. Those raw results and their complete packets remain immutable. A subsequent independent source review found that the original cancellation fixture's task-drain signal fires on Task settlement, and its provider-completion return is upstream of the production consumer callback. Neither signal by itself proves that the late production callback has completed all filesystem work. The cancellation task remains open, and root integration of the cancellation successor remains held for this missing witness.

The historical native-acceptance.json is retained byte for byte as a raw R2 record. It must be read with this correction. A new consumer-fence native result has not been obtained.

## Actual observer design

The new per-instance NSItemProvider test subclass overrides only loadFileRepresentation(forTypeIdentifier:completionHandler:). It invokes super exactly once with the identical identifier, returns the exact native Progress, and forwards the actual Foundation URL and error without substitution. A defer after the received completion returns records the consumer fence separately from Swift Task settlement. A real native positive control verifies the forwarding route, original source bytes, NSError identity and returned Progress identity.

The late-success and late-error cases hold the actual callback before forwarding, cancel on an independent task, then release the bounded gate and await the production callback's return before examining files. The registration and 24-request concurrent cases also await each real consumer callback. Gates have an eight-second bound. Failure cleanup opens gates, releases original provider completions and drains separate task/consumer expectations; it retains the owned fixture if completion cannot be proven. There is no global swizzle, fabricated callback, alternate provider API, replacement SDK, product observer or timing sleep.

This instrumentation does not deterministically suspend the product in the middle of its copy. That exact branch remains uninstrumented; no mid-copy native qualification is asserted.

## Frozen additive methods

- testObserverReturnsOriginalProgressAndForwardsActualNativeValues
- testSuccessfulOriginalCopyIsVerifiedAfterConsumerFence
- testActualNativeSuccessForwardedAfterCancellationLeavesNoImport
- testActualNativeErrorForwardedAfterCancellationDoesNotReplaceIt
- testCancellationDuringRegistrationDrainsActualConsumerCallback
- testConcurrentNativeCallbacksReturnBeforeFilesystemPostconditions

Source SHA256: 46e6639635fff50b8068fb9e6a4f797e4b599d30cbab0dfd4e8783c513de53fb. The exact preserved files, historical packet hashes, three-host audit and native hold are in callback-drain-plan.json.

## Execution boundary

Native compilation and the six selected methods are NOT_RUN. At 06:36:05 UTC Mac1 had approximately 16.584 GB free against 14 GiB of retained foreign leases plus the unchanged 4 GiB OS margin. There is no new native allocation or Mac materialization. Small source delivery uses the existing GitHub connector on an isolated ordinary descendant; it does not start CI or substitute another execution platform. Future admission must re-read actual leases, numeric process capacity, memory and disk. The possible phase forecast is 0.5 GiB incremental disk, 1 GiB resident memory and 40 processes, with no simulator and the already owned cache only after all sealed custody checks.

The original App, UI, device and document-picker gates remain NOT_RUN. The prior16 need not be repeated merely to record the additive fence; exact unchanged source bindings and retained runtime packets are required.
