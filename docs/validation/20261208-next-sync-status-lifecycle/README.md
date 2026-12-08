# Original SyncStatus registration and event lifetime

The original SyncStatusStorage now awaits the existing EventBunchSubscribtion.addHandlerAwaiting boundary before startSubscription returns. Its previous addHandler scheduled the actual registration in a Task, leaving a gap after the start API returned. The existing dispatcher may also already have captured a handler when its AnyCancellable is cancelled; an event from that retired handler must not repopulate a store that stop has cleared.

## Changed behavior

Each start installs its own registration identity before awaiting the original registration API. A later start or stop retires that identity before cancelling its handle. When an older registration eventually returns, it cancels only its own handle. It cannot replace or clear the newer registration.

The original AtomicStorage holds a cancellation flag and a weak AnyCancellable reference. A cancellation handler marks the attempt synchronously, including while registration is suspended. Installing and cancelling the handle share that small state; cancellation itself occurs after the lock is released. The weak handle avoids a cycle through the event closure. The actor checks identity and cancellation for each original event. In particular, synchronous Combine publication can cancel an in-flight start without a lock reentrancy deadlock or publication of the following event in that bunch.

An already-cancelled start does not replace an existing subscription. Cancellation of an in-progress start rejects its captured events and cancels its returned handle. If cancellation is observed before canInstall commits, the returned handle is cancelled and the still-current cache is cleared. If cancellation arrives after installation commits but before start returns, the handle is cancelled and further events are fenced, while an earlier snapshot can remain until explicit stop. An old completion never clears a replacement; an event already past its guard is not rolled back. Cancellation of a start task after the method has returned does not replace the explicit stop API. Cleanup is safe before installation, after a cancelled start and when repeated. The old nil-subscription debug assertion was removed because these are now valid cleanup states; no test assertion or Native acceptance gate was weakened.

The public protocol, no-argument initializer, per-space compactMap behavior, all-space publisher, original protobuf values and IDs, parent-metadata retention workaround, dispatcher, Login/Invocation lifecycle, RPC/SDK and DI remain intact. No NetworkConnectionDaemon change was made: the bounded current caller analysis found the existing LoginStateService fence, so that candidate was rejected instead of claiming a reachable App failure.

## Genuine regression fixtures

AnytypeTests/Services/SyncStatusStorageLifecycleTests.swift contains 15 genuine XCTest methods. One uses the unmodified original dispatcher and default initializer. The others hold only the existing async registration boundary while retaining real EventsBunch callbacks and real AnyCancellable handles. A retained callback is deliberately invoked after cancellation to model the original dispatcher's already-captured closure. The internal registration initializer is a candidate-only deterministic seam, not an alternative engine or provider; the unchanged historical source does not expose this initializer, so this packet does not claim a same-fixture historical baseline build.

Coverage includes the completed-registration boundary; events before registration returns; real per-space and full payload retention; stop and late callback; replacement; reversed registration completions; cancellation before entry and during suspension; an old cancelled completion versus a live replacement; synchronous cancellation inside a Combine sink; safe repeated cleanup; weak store lifetime; unrelated/local events; and cancelling an already-completed start task.

Owned start witnesses use two-second XCTest waits. On a timeout the test fails, cancels its retained task and releases every controlled registration; it does not call an unbounded task.value or claim a drain/PASS. On a completed witness it joins the actual retained task. No sleeps, timing benchmark, skip or relaxed result count is introduced.

## Status and provenance

SOURCE ONLY. All 15 XCTest methods are NOT_RUN. No Swift compilation, App launch, iPad/iPhone test, Native allocation or TestFlight action is claimed. Original Core/Bookmark supervisor memory failures remain separate and unchanged. No current App/P0 incident is attributed to this source defect.

Owner: agent-e5f3e53795564c35a8d9e0db3f7368b4 / chat-3c33b21eeb3f4aae90058dc1f3074308.
Task: https://app.asana.com/0/1219604672449660/1221282577372140
Base: 83eac610282470663ef9ae493070ee4576f07d49.
Original store blob: 1e19bdcad854671f4d207593cdad4a8efeb5087f, identical to freshly read upstream develop 7f4faf14b1d14274564a182c223d408527ce028f.
Branch: codex/chatgpt-wave15-next-sync-status-lifecycle-20261208.

Fresh exact-path observations covered 362/412/359 registered GCP/Mac1/Mac2 rows and found no exact dirty path. All 2,573 observed child groups and three original transports closed. Bounded discovery and 342 unknown rows remain protected; this is not a claim of exhaustive global discovery or an owner release. All present source bodies were the original blob1e19. The full private ownership proof is referenced by hash in source-authority-summary-r1.json; foreign registrations and full raw receipts are not published.

Budget: existing source64MiB disk/256MiB RAM; Native0. Only the existing store, the new genuine test file and this documentation are included in this branch.

## Reviewed evidence corrections

The original r1 conservation record is retained. Its publisher digest was computed from an empty author-side slice; source-conservation-r2.json supersedes that field with both complete, unchanged publisher bodies (206 and200 bytes) and their SHA256 digests. Joined with two newline bytes, the digest is79bbe860079312a303b08c67bff64359a9554af6d6ce0cb2e33baf7b8273981c. The complete three-operation source inverse remains valid.

The independent Research review b2304ccb is included unchanged under peer-reviews/research/. It found no runtime correction to request and required only this digest correction and the precise cancellation boundary described above. All15 genuine methods remain NOT_RUN. Product44c7ddec and fixture100a3f39 are unchanged by this documentation-only successor.
