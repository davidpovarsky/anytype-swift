# Independent PropertyDetails snapshot source review

SOURCE_CLEAR at 5647d0c7633413d0d50e174bf6775372b762426d. No actionable source defect found.

The original zero-argument production callback still acquires multispaceSubscriptionHelper.data.values.flatMap once. The new synchronous internal rebuild constructs a local dictionary outside the original AtomicStorage lock and assigns it once. The full value getter/setter are protected by the original OSAllocatedUnfairLock. Readers retain a Swift value snapshot; later replacement cannot expose the intermediate dictionary-building state.

relationsDetails(keys:spaceId:) captures searchDetailsByKey.value exactly once before keys.map. Ordered requests and duplicate requested keys therefore resolve against one complete published cache, with the unchanged deleted-property constructor for every missing key. Single string/bundled-key reads each acquire one complete snapshot. The unchanged ids/space overloads still read the original helper; no stronger guarantee is claimed for those separate APIs.

The original Container subscriptionDataBuilder, MultispaceOneActiveSubscriptionHelper initialization, original start/stop/prepare calls and sync publication remain unchanged. The full original helper, protocol and genuine Services.PropertyDetails were read independently. No subscription, provider, SDK, DI or persistence replacement was introduced.

The new readValues closure is a nonescaping synchronous internal method reached by the actual zero-argument production path. It is used to suspend genuine snapshot acquisition and seed genuine PropertyDetails in the same real store, not a copied cache or model. It is absent from the historical original; this candidate-only fixture cannot be represented as an executable unchanged historical baseline.

The deterministic suspended-acquisition fixture verifies that the previous complete lookup remains readable until publication; the reentrant acquisition fixture checks that no cache lock surrounds the callback. The 256-publication/2048-batch fixture is a finite real stress schedule, not proof that every possible scheduler interleaving occurred. Publication completion order is not upgraded to a generation/serialization guarantee; overlapping writers may still finish in either order, as outside this scoped fix.

Both GCD workers hold strong references to their own store, values, semaphores, group and AtomicStorage timeout flag. Waits are bounded (3-second entry/release, 5-second joins); deferred signals and joins run on assertion/throw exit. Queue-owned captures remain alive if a join times out, and the timeout fails the test; no worker cancellation or guaranteed drain beyond the observed wait is claimed without runtime.

Full12 immutable Git bodies46,434B match the GCP originals. All5 forward/reverse operations restore the complete original4,160B production body from the4,626B candidate. The9,404B fixture has9 genuine methods.

Swift compilation,9XCTest, native subscription, App mounting and iPad/iPhone acceptance remain NOT_RUN. This source-only review grants no Native invocation or ownership/resource release.
