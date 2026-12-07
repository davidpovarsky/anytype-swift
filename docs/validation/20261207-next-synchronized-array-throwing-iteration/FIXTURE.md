# Original-type throwing iteration fixture

Ten XCTest methods exercise the original public SynchronizedArray class. The fixture is byte-identical for the original baseline and the candidate. It imports AnytypeCore and does not replace the class, storage or lock, add a production seam, or change a caller.

The original implementation acquires its private NSLock, invokes a throwing callback, then unlocks only on the normal path. The candidate defers that same unlock within the same locked function. The callback remains under the original nonrecursive lock; reentrant access to this same array from a callback remains unsupported.

The synchronous fixture helper proves the exact known two-field Mirror shape before calling forEach. It retains the actual sole NSLock and entry pthread identity. No contender, suspension or escaping callback occurs before the exit witness. NSLock.try observes release without blocking. A keepAlways attachment and XCTAssertTrue record the actual release result before any cleanup. On the original throwing path alone, a failed try may be cleaned up by releasing that exact exclusively owned lock on its original thread. That cleanup is separately recorded and never turns the failed release assertion into passing behavior. A failed layout/thread/ownership premise refuses unproved unlocking and retains the fixture object.

Behavioral assertions check exact error object identity, stop-at-first-error, ordered duplicate occurrences, whole unchanged storage, repeated failures, locally caught errors, original reads, subscript changes, append, remove and mutate behavior. A separate nonblocking in-callback lock witness protects original callback-under-lock semantics.

The final method starts eight groups of sixteen original appends only after the recorded release/cleanup boundary. It waits at most five seconds for operations and five seconds for a barrier fence. The barrier proves preceding append blocks completed; it is not a claim of closure-storage deallocation. Failure to drain is recorded and retains the still-used objects. No blocked worker is introduced before recovering the known original baseline lock leak. Returning from successful waits is the operation/fence witness.

All attachments use keepAlways. There are no fixture-owned temporary files to delete. Source preparation does not prove native behavior or scheduling interleavings. The whole original AnytypeCore/dependency route, toolchain, exact test selectors, bounded process cleanup and complete result custody require a separate frozen native proposal and Root resource grant.
