# Independent source review — SyncStatus lifetime

The frozen original SyncStatus change at c20fc4bebb02a358cc61cb8dd89356f74f0c564d is source-clear. The reviewer independently fetched and compared 17 complete Git bodies (262,244 bytes), replayed the full three-operation source inverse in both directions, and read all 15 genuine fixture methods. No runtime or fixture change is requested.

The new await closes the original deferred-registration gap. Distinct registration identities prevent an older completion or a callback retained before stop from replacing the current subscription or repopulating a cleared store. Cancellation uses the original AtomicStorage only for the flag/weak handle; arbitrary cancellation runs after the lock is released. Publisher methods, original event payloads and the metadata workaround remain intact.

Two documentation corrections are necessary and already acknowledged by the owner. The published publisher hash represents an empty author-side slice; this review records both complete unchanged publisher bodies and their actual hashes. The README also overstates cache clearing for cancellation after installation has committed. That race can cancel the handle and fence subsequent events while leaving an earlier snapshot until the explicit stop operation. The source is preserved; the owner will add a normal docs correction.

The fixture uses real original event values, Combine sinks and cancellables. The controlled seam changes only the timing of the existing registration boundary. Successful finite witnesses are followed by joining the retained task; a timeout is a failure with cancellation/release, without a false drain claim. A historical same-fixture baseline is not claimed because the seam is new.

All 15 tests, Swift type checking, App execution and device behavior remain NOT_RUN. The review made no Mac call, product edit, Native invocation or ownership transfer. The retained source, metadata failures and original producer history remain unchanged.
