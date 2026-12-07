# Original SpaceRecency interaction preservation

Source-only claim1221202794823909, allocated by Root after fresh Asana/HB/GitHub/all-three-host checks. Basee8b7064b0aae93d424066bf3faa4a3189f60a906.

The original singleton is called after genuine QuickCapture saves and original ActiveSpaceManager opens. Those callers use different actors. UserDefaultStorage synchronizes each value get and set, but the caller's read-modify-write is separate. Two concurrent different-space updates can overwrite one another. Recent-space ordering and QuickCapture's preferred target consume these dates.

The candidate adds one per-instance NSLock around the original read, Date.now assignment and original store write. The empty-ID guard stays before the lock; defer always unlocks. lastInteractionDates continues returning the original storage snapshot. The construction seam accepts only the original concrete UserDefaultStorage<[String:Date]>. Its default still uses keyUserData.SpaceRecency/default[:]. No protocol, DI, caller, Date clock, schema, UserDefaults wrapper, SDK or original producer implementation changes.

## Ownership and provenance

Only original Anytype/Sources/ServiceLayer/SpaceRecency/SpaceRecencyStorage.swift, new AnyTypeTests/Services/SpaceRecencyStorageTests.swift, and this named documentation directory are allocated.

Original blob4af1b080f206eb0d0f30a2a6ef17dd6950a3559e is identical at Root, original SDK sourcef34d0ffecf613c1219ac5bab00ae2bde2ca03507 and original Anyproto upstream7f4faf14b1d14274564a182c223d408527ce028f. Generic UserDefaultStorage remains blob3f387ada24c7ba17b44486ce769d5ee02bc7b7e1; its original explicit cross-process warning remains in force.

Fresh full project166 tasks/notes and current HB/inbox show no conflicting scoped claim. All known registrations were rechecked at19:53UTC: Mac1 326rows/161common repositories; Mac2 321/228; GCP31/1. All189 found product copies have the same original blob and no scoped dirty state. Missing/bare/unreadable/truncated discovery remains UNKNOWN; no ownership release follows from absence or age. Exact evidence hashes are in source-preimages.json. Original Anyproto and SDK/App/Heart/Journal/Auth producers remain held.

## Genuine fixture contract

Nine methods use the actual original UserDefaultStorage and its actual JSON Data in UserDefaults.standard under fresh UUID keys. No fake storage, copied getter/setter, clock replacement or manual failure callback is used. The separate downstream component conditional import is explicitly harness-only; the original source file is compiled whole if that route is later admitted.

Tests cover empty storage/no write; empty-ID exact byte preservation; Date.now and unchanged other records; value snapshot independence;32×16 concurrent distinct-space writes;16 concurrent repeated/shared+distinct writers; simultaneous reader snapshots; new original storage reading completed persisted writes; and separate owned keys.

Concurrency uses bounded real Dispatch workers, a start semaphore, exact completion counts and a real DispatchGroup terminal wait. Timeout retains owned keys and never permits cleanup. After a genuinely drained body, the fixture always attaches the original persisted JSON bytes and owner/drain witness before removing only its two UUID-owned keys. This decision never relies on XCTestCaseRun.failureCount. Throw/undrained paths retain keys and capture diagnostics. This is source intent only until actual native execution proves it.

The supported atomicity boundary is one service instance, including the original singleton's callers. Separate service/storage instances and other processes are not coordinated by this lock. No cross-process UserDefaults consistency, flush/durable-write, mounted QuickCapture, backend ACK, or performance guarantee is claimed.

## Validation status

Both baseline constructor seam and candidate use the same full fixture. Product/source review is pending. Native is NOT_RUN and not allocated. A genuine route must compile the complete original AnytypeCore package and its original dependency closure under the installed matching toolchain; no surrogate module is permitted. Any real baseline failure or pass will be reported as observed.
