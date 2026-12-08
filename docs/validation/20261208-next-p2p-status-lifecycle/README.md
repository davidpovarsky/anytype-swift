# Original P2P subscription lifetime

## Product correction

The original consumer returned after calling the event bus's nonisolated addHandler, which installs the handler in a separate Task. Awaiting consumer startup therefore did not establish that registration was complete. The original native message adapter independently drains its AsyncStream, and a dispatcher can select a callback before cleanup. Login's start/RPC owner checks do not join that deferred registration or retire a callback already selected.

The original P2P consumer now awaits the existing addHandlerAwaiting. Each start owns a local registration identity. Stop retires that identity before cancelling the handle and clearing the original store. An older registration that returns after stop or replacement cancels only its own handle. Each event in a bunch checks the current identity and cancellation flag before updating the original P2P payload.

This consumes the accepted SyncStatus lifetime mechanism in the P2P consumer itself. The internal injected initializer suspends only the same original registration boundary for genuine tests. The default path remains the original dispatcher. There is no replacement SDK, storage, provider or shared lifecycle framework.

## Preserved contracts

The public protocol and complete statusPublisher body are byte exact. AtomicPublishedStorage and compactMap are unchanged: existing subscribers receive no nil event when cleanup removes a key. A fixture's fresh subscription reads the original CurrentValueSubject snapshot synchronously. Space IDs, whitespace, empty keys and complete protobuf values, including unknown status values, retain the original dictionary semantics. Unrelated middleware/local events remain ignored.

Cancellation fences later event checks; it is not a rollback of an already committed value. A prior value can remain until the pending start refuses installation or explicit stop clears it. Cancellation after the installation commit check does not promise an immediate cache clear. Cancelling a completed start is not a retroactive stop. An already checked event can finish if cancellation occurs after its check. The fixture makes these boundaries explicit.

## Fifteen genuine fixtures

The new AnytypeTests fixture uses the actual P2PStatusStorage, EventsBunch, P2PStatusInfo, AnyCancellable and original dispatcher. The full suspension driver's bytes are reused from the accepted SyncStatus fixture. It delays registration return and retains a real selected callback; it does not implement a replacement event bus.

Methods cover immediate original-dispatch delivery, suspended registration, per-space/opaque values, stale callbacks after stop, replacement ownership, late returns, cancellation before entry and while suspended, cancellation during synchronous publication, repeated cleanup, deallocation and completed-start behavior. Owned starts have finite two-second XCTest witnesses and explicit continuation release. Timeout is failure, never a claim of a drained task.

## Ownership and provenance

Base: 83eac610282470663ef9ae493070ee4576f07d49.
Task1221288447145234 under original offline/integration parent1220709844622733.
Writer agent-e5f3e53795564c35a8d9e0db3f7368b4, run chat-3c33b21eeb3f4aae90058dc1f3074308.

Fresh Asana/Git/Heartbeat and exact registered-worktree evidence remains private. The three-host original audit closed all2597 observed command groups and three GCP transports. No exact dirty path or nonoriginal materialized P2P body was found. Four broken historical registrations still contained the exact original source; they, missing/bare roots and discovery-limit unknowns remain protected. Only P2PStatusStorage, one new fixture and these docs are claimed. Original dispatcher/login/RPC/SDK/Heart/DI sources stay with their existing owners.

## Validation boundary

All15 XCTest methods are NOT_RUN. Source inverse and conservation checks ran in GCP only. There is no Swift compile, Native/App acceptance, iPad/iPhone observation, performance measurement or claim that this is the current P0 cause. A source-checker signature ambiguity was corrected only in the checker, with the original diagnostic retained and production/fixture bytes unchanged.
