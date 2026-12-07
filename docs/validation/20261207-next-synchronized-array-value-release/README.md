# SynchronizedArray value release after unlock

Task: 1221257475746888. Root source allocation: d308c16cd272c9e348208bbb22c7e5eaf847ce7468d417aa862a745b5cbd18fa.

## Original problem and exact change

At qualified source 83eac610282470663ef9ae493070ee4576f07d49, the original subscript setter, removeAll(), and removeAll(where:) mutate storage while its NSLock is held. If such an operation removes the last owning reference, an element's deinitializer can run before unlock. A deinitializer that waits for another operation on this same original container can therefore wait on the held lock. This is a source-level lifetime defect; no current application hang is asserted.

The candidate changes exactly three original implementation blocks. The setter retains the replaced T. removeAll() retains the old array value. Predicate removal retains each selected T before returning true to the original Array.removeAll(where:) implementation. Each operation ends its retention with withExtendedLifetime only after the same original lock.unlock().

Public signatures, storage and NSLock, element order, the original predicate call under the lock, and every other method are unchanged. In particular, this candidate does not modify the generic mutate closure contract or the original forEach implementation. The separately owned throwing-forEach candidate and its fixture/controller remain frozen.

## Cost and copy-on-write decision

For one replacement, the added retention is one T; the code does not snapshot the entire array.

For removeAll(), retaining the original array value preserves its backing storage until unlock. This code does not enumerate or copy its elements into a second array. Removed elements still need to be destroyed; the change places that destruction after unlocking.

For removeAll(where:), the chosen implementation adds a temporary [T] with k selected elements. It adds O(k) retained entries and amortized O(k) append work, where k is the number removed. It deliberately avoids taking a second whole-storage array value before the mutating predicate operation, which would introduce an additional whole-buffer sharing relationship. The original algorithm still visits the same elements and owns its ordering and compaction behavior. Existing external array snapshots can still require the original copy-on-write behavior. If no elements match, the new buffer remains empty; if all match, k equals n. Retention can copy a value-type element into the temporary buffer, just as any Array<T> insertion does.

Exact allocator traffic, peak RSS, native timing, and toolchain-specific ARC optimizations are NOT_MEASURED. This is a source-level complexity assessment, not a benchmark or a claim that all copies disappear.

## Ten original-type regression fixtures

The fixture imports the actual AnytypeCore module and constructs its original SynchronizedArray. It does not copy the production class or inject a private test seam.

The cases cover reference replacement, a reference inside a value-type element, clear, selective predicate removal and survivor order, empty/all-matching predicates, no-match lifetime preservation, self-assignment, an externally retained original snapshot, a held original predicate with a real reader, and four real writer blocks plus one snapshot-reader block.

The lifetime witness is derived from the already source-reviewed Dictionary fixture. A real element deinitializer starts a real queued read against the same original container. It records separately whether the reader body entered and whether the original read returned before that deinitializer finished. Each wait is bounded. Later reader completion cannot rewrite the recorded timeout. There is no forced unlock or cleanup that turns a failed witness into a pass.

Every introduced reader/worker is tracked by an actual DispatchGroup and then a queue barrier. Timeout paths attach the actual evidence and retain unresolved objects. The held-predicate test's short nonreturn observation is explicitly a bounded scheduling observation; it does not prove all possible interleavings. Predicates and final survivor order are checked separately.

## Validation boundary

- Identical fixture bytes are used for the fixture-only original baseline and the candidate.
- The complete three-block forward and reverse transformation restores the exact original 2,066-byte source.
- Source and Package.swift bindings are retained in original-contracts-r1.json.
- Native Swift compilation and all ten tests are NOT_RUN. No expected-red result is substituted for an actual baseline result.
- Future execution must use the complete original AnytypeCore package/test target and original dependencies under a separate resource allocation. No arbitrary source subset, replacement module, simulator/device claim, or App-hang claim is made.
- Engine preparation remains source64 MiB disk /256 MiB RAM, Native0. Physical original caches, evidence, and other owners remain protected.
